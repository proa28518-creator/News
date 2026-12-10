"""r6 PEN -> TOWN (user notes 2026-12-02): the cow that walks across the lens. Used by BOTH anim_r6_s2a.py (corral, night)
and anim_r6_s2.py (town, morning), so at the cut the cow is in exactly the same place relative to the camera, walking in the
same phase: the corral render shows its head coming in and the hide filling the frame, the town render shows the hide and
its tail leaving. The cut (cut frame WIPE["cut"]) hides behind it.
Cut frames: frame 1 = VO 13.46 s. The corral scene frame = NB + s, the town scene frame = s."""
import bpy, math
from mathutils import Vector

FPS = 24
# v: a brisk walk-trot past the lens; flank: lens -> the near flank (m); half: flank -> the cow's centre line
WIPE = dict(cut=32.0, v=4.5, flank=0.30, half=0.36, seed=47, skinny=1.0, cam_h=1.25, lens=25.0, pitch_drop=0.28, look_d=3.8)
# v1 test: seed 47 (grey roan) read pale blue at night and mid-grey by day - a big jump at the cut. A black-and-white coat
# is dark in both lights.
WIPE["seed"] = 42
# v2: the flank closer (0.30 -> 0.22 m): at 0.30 the top rows still saw sky / street over the cow's back (84-94% covered)
WIPE["flank"] = 0.22


# the END wipe into S3 (S3 opens on a dark cow's hide filling the frame): a black-and-white cow crosses the town lens,
# head in from f~104 (after "pound."), the frame full of its hide f110-113
WIPE_END = dict(WIPE, cut=114.6, seed=50, flank=0.20)   # v2: + the town camera comes down to 1.30 m by f113


def u_of(s, P=None):
    """lateral position (m, + = camera right) of the cow's root at cut frame s: it walks right -> left, centred at the cut"""
    P = P or WIPE
    return -P["v"] * (s - P["cut"]) / FPS


def ground_axes(loc, at):
    fwd = Vector((at.x - loc.x, at.y - loc.y, 0.0)).normalized()
    right = Vector((fwd.y, -fwd.x, 0.0))   # camera right (view -Z, up +Z)
    return fwd, right


def make_wipe_cow(TC, R4, gz, cam_loc, cam_at, scene_frames, s_of, log=print, P=None):
    """build the cow and key it on the line across the camera axis (fixed in the world from the camera at the cut).
    scene_frames: the scene frames to key; s_of(scene_frame) -> cut frame."""
    sc = bpy.context.scene; WIPE = P or globals()["WIPE"]
    fwd, right = ground_axes(cam_loc, cam_at)
    base = Vector((cam_loc.x, cam_loc.y, 0.0)) + fwd * (WIPE["flank"] + WIPE["half"])
    dirv = -right; yaw = math.atan2(dirv.y, dirv.x)
    arm = TC.make_cow(seed=WIPE["seed"], at=(base.x, base.y, gz(base.x, base.y)), yaw=yaw, action="Walk", frame=1,
                      skinny=WIPE["skinny"], scale=TC.COW_SCALE)
    top = R4.top_of(arm)
    # the walk on the NLA, phase locked to the cut frame (identical in both renders)
    walk = R4.cow_act("Walk"); best, n_ = R4.cow_speed(arm, "Walk")
    mul = 1.84   # fixed (the corral probe measured 0.102 m/f -> x1.84; the town's probe finds no feet): same cadence in both renders
    ad = arm.animation_data or arm.animation_data_create(); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    tr = ad.nla_tracks.new(); s0_scene = scene_frames[0] - (s_of(scene_frames[0]) + 40.0)   # scene frame of s = -40
    st = tr.strips.new("wipe_walk", int(round(s0_scene)), walk); st.scale = 1.0 / mul; st.repeat = 80
    for o in bpy.data.objects:   # no tongue / open mouth on the passer-by
        if o.name.startswith("cow%d_" % WIPE["seed"]) and ("tongue" in o.name or o.name.endswith("_mouth")): o.hide_render = True
    for f in scene_frames:
        s = s_of(f); p = base + right * u_of(s, WIPE)
        top.location = Vector((p.x, p.y, gz(p.x, p.y))); top.keyframe_insert("location", frame=f)
    log("WIPE cow seed %d: line through %s, heading %.0f deg, walk native %.3f m/f -> x%.2f, strip start %d, cut s%.1f"
        % (WIPE["seed"], tuple(round(v, 2) for v in base), math.degrees(yaw), best, mul, int(round(s0_scene)), WIPE["cut"]))
    return dict(arm=arm, top=top, base=base, right=right, fwd=fwd, seed=WIPE["seed"])


def wipe_cover(cow, cam, s):
    """fraction of a 9x16 grid of camera rays that hit the wipe cow's meshes (debug: is the frame filled?)"""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    meshes = {o.name for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == cow["arm"] for m in o.modifiers)}
    q = cam.matrix_world.to_quaternion(); C = cam.matrix_world.translation; n = cam.data.lens
    hw, hh = 10.125 / n, 18.0 / n; hit = 0; tot = 0
    for i in range(9):
        for j in range(16):
            x = (-1 + 2 * (i + 0.5) / 9) * hw; y = (-1 + 2 * (j + 0.5) / 16) * hh
            d = (q @ Vector((x, y, -1))).normalized(); r = sc.ray_cast(dg, C, d, distance=3.0)
            tot += 1
            if r[0] and r[4] is not None and (r[4].name in meshes or r[4].name.startswith("cow%d_" % cow.get("seed", WIPE["seed"]))): hit += 1
    return hit / tot


class gpu_lock:
    """the machine-wide GPU lock (STORY/dbg/gpu_lock mkdir), taken only around the render loop so the hold stays short"""
    def __init__(self, here, log=print): import os; self.d = os.path.join(here, "dbg", "gpu_lock"); self.log = log
    def __enter__(self):
        import os, time; t0 = time.time()
        while True:
            try: os.mkdir(self.d); break
            except FileExistsError: time.sleep(1)
        self.log("GPU lock taken after %.0fs" % (time.time() - t0)); return self
    def __exit__(self, *exc):
        import os
        try: os.rmdir(self.d)
        except Exception as e: self.log("GPU lock release failed", e)
        self.log("GPU lock released"); return False


# ================================================================ v4 (user 2026-12-02): REAL HENS and FLYING BIRDS
# The set's procedural hens (sets.chicken: a lathe body + a loose sphere head) "are weird", the bodies aren't
# connected. They are swapped for a downloaded CC0 rigged hen with its own clips (Walk / Pecking / Eating / Idle):
#   "Chicken (animated)" by Cestmir Dammer, CC0, https://opengameart.org/content/chicken-animated
#   rick-match/assets/dl_chicken/ (chickenV2.blend + textures/, LICENSE.txt). The Quaternius poly.pizza chicken
#   (ineV9pU5VL, Ultimate Monsters) was checked first and rejected: a legless blob monster, not a hen.
# The .blend is untrusted: it is only ever read with bpy.data.libraries.load (objects + actions; no scripts, no texts).
# Reusable from any section:  H = hen_template(ROOT);  h = make_hen(H, "henA", (x, y), yaw_deg, gz, TC=TC)
#                             hen_drive(H, h, plan, frames, gz)    swap_set_hens(names)  (hides sets.py's hens)
import os

HEN_FWD_YAW = math.pi / 2     # the asset faces -Y; +90 deg about Z turns it to face +X (yaw 0 = +X, like sets.chicken)
_HEN = {}


def _hen_material(tex_dir, name="hen_feathers"):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    b = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    tx = N.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(os.path.join(tex_dir, "UV-Texture.png"), check_existing=True)
    Lk(uv.outputs["UV"], tx.inputs["Vector"])
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 1.15; hs.inputs["Value"].default_value = 1.05
    Lk(tx.outputs["Color"], hs.inputs["Color"]); Lk(hs.outputs["Color"], b.inputs["Base Color"])
    nm_img = os.path.join(tex_dir, "ChickenNorm.png")
    if os.path.exists(nm_img):
        tn = N.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(nm_img, check_existing=True); tn.image.colorspace_settings.name = "Non-Color"
        Lk(uv.outputs["UV"], tn.inputs["Vector"]); nmap = N.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = 0.5
        nmap.uv_map = "UVMap"; Lk(tn.outputs["Color"], nmap.inputs["Color"]); Lk(nmap.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.25
    if "Sheen Weight" in b.inputs: b.inputs["Sheen Weight"].default_value = 0.3
    return m


def _eye_material(name="hen_eye"):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.012, 0.008, 0.005, 1.0); b.inputs["Roughness"].default_value = 0.18
    return m


def hen_template(root, log=print):
    """load the CC0 hen once (objects + actions only) and keep it out of the scene as the template"""
    if _HEN: return _HEN
    d = os.path.join(root, "assets", "dl_chicken"); blend = os.path.join(d, "chickenV2.blend")
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("Armature", "Chicken", "Eyes")]
        dst.actions = list(src.actions)
    objs = {o.name.split(".")[0]: o for o in dst.objects if o is not None}
    acts = {}
    for a in dst.actions:
        if a is None: continue
        nm = a.name.split(".")[0]; a.name = "hen_" + nm; a.use_fake_user = True; acts[nm] = a
    arm, body, eyes = objs["Armature"], objs["Chicken"], objs["Eyes"]
    feathers = _hen_material(os.path.join(d, "textures"))
    for i in range(len(body.data.materials)): body.data.materials[i] = feathers
    for i in range(len(eyes.data.materials)): eyes.data.materials[i] = _eye_material()
    arm.animation_data_create(); arm.animation_data.action = None
    Mb = arm.matrix_basis @ body.matrix_parent_inverse @ body.matrix_basis   # the template is not in a scene: no matrix_world
    zs = [(Mb @ v.co).z for v in body.data.vertices]
    _HEN.update(arm=arm, body=body, eyes=eyes, acts=acts, h_units=max(zs) - min(zs), z0_units=min(zs), dir=d)
    log("hen template: %d clips %s, rest height %.2f units" % (len(acts), sorted(acts), _HEN["h_units"]))
    return _HEN


def _slot(strip_or_ad, act):
    if len(getattr(act, "slots", [])):
        try: strip_or_ad.action_slot = act.slots[0]
        except Exception: pass


def make_hen(H, name, xy, yaw_deg, gz, height=0.46, TC=None, ink=0.0045, coll=None):
    """one hen: a root empty on the ground (yaw 0 faces +X), the armature + body + eyes copied from the template under it.
    Returns dict(root, arm, meshes, s)."""
    sc = bpy.context.scene; coll = coll or sc.collection
    root = bpy.data.objects.new(name, None); coll.objects.link(root); root.rotation_mode = "XYZ"
    root.location = (xy[0], xy[1], gz(xy[0], xy[1])); root.rotation_euler = (0, 0, math.radians(yaw_deg))
    s = height / H["h_units"]
    arm = H["arm"].copy(); arm.name = name + "_arm"; coll.objects.link(arm)
    arm.animation_data_create(); arm.animation_data.action = None
    arm.parent = root; arm.matrix_parent_inverse.identity(); arm.rotation_mode = "XYZ"
    arm.location = (0, 0, -H["z0_units"] * s); arm.rotation_euler = (0, 0, HEN_FWD_YAW); arm.scale = (s, s, s)
    meshes = []
    for src in (H["body"], H["eyes"]):
        o = src.copy(); o.name = name + "_" + src.name.split(".")[0].lower(); coll.objects.link(o)
        o.parent = arm; o.matrix_parent_inverse = src.matrix_parent_inverse.copy()
        for md in o.modifiers:
            if md.type == "ARMATURE": md.object = arm
        for md in list(o.modifiers):
            if md.type == "MULTIRES": o.modifiers.remove(md)
        meshes.append(o)
    bpy.context.view_layer.update()
    if TC is not None and ink:
        try: meshes.append(TC.add_ink(meshes[0], ink))
        except Exception as e: print("hen ink failed", e)
    return dict(root=root, arm=arm, meshes=meshes, s=s, name=name)


def hen_feet(h):
    """world positions of the two feet (middle toe bases) of a hen at the current frame"""
    arm = h["arm"]; return [arm.matrix_world @ arm.pose.bones[k].head for k in ("Finger3_L", "Finger3_R") if k in arm.pose.bones]


def hen_walk_speed(H, h):
    """metres per clip frame the Walk clip's planted foot slides back (the root advances that much, the foot stays put)"""
    sc = bpy.context.scene; arm = h["arm"]; ad = arm.animation_data; act = H["acts"]["Walk"]
    keep = sc.frame_current; ad.action = act; _slot(ad, act)
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1]); rows = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); bpy.context.view_layer.update(); rows.append(hen_feet(h))
    ad.action = None; sc.frame_set(keep)
    fwd = arm.matrix_world.to_3x3() @ Vector((0, -1, 0)); fwd.z = 0; fwd.normalize()
    v = []
    for k in range(len(rows[0])):
        zs = [r[k].z for r in rows]; zmin = min(zs); tol = 0.15 * (max(zs) - zmin)
        for i in range(len(rows) - 1):
            if rows[i][k].z < zmin + tol and rows[i + 1][k].z < zmin + tol:
                v.append(-(rows[i + 1][k] - rows[i][k]).dot(fwd))
    v.sort()
    return (v[len(v) // 2] if v else 0.0), (f1 - f0 + 1)


def hen_drive(H, h, plan, frames, gz, walk_mpf=None, seed=0, blend=3, log=print):
    """plan: [(f0, f1, kind, arg)] in order, kind in
         "idle"  (arg: None / "Idle2")   stands, looks round (Idle1 underneath everything)
         "peck"                          BeginPecking, Pecking1-3 looped, EndPecking
         "eat"                           the Eating clip
         "walk"  (arg: (x, y) target)    walks there, the root advanced at the clip's own foot speed (feet planted)
    The clips go on the NLA (blended `blend` frames); the root xy/yaw are keyed every frame."""
    arm = h["arm"]; ad = arm.animation_data; ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    if walk_mpf is None: walk_mpf = hen_walk_speed(H, h)[0]   # measured on the bare clip, before the NLA exists
    A = H["acts"]; r = _random(seed)
    base = ad.nla_tracks.new(); base.name = "base"
    st = base.strips.new("idle", int(frames[0]) - 80, A["Idle1"]); _slot(st, A["Idle1"])
    st.repeat = 30.0; st.scale = 1.0
    tracks = [ad.nla_tracks.new(), ad.nla_tracks.new()]
    root = h["root"]; pos = Vector(root.location[:2]); yaw = math.degrees(root.rotation_euler.z)
    keys = {}; ti = 0; log_ = []
    for (f0, f1, kind, arg) in plan:
        seg = []
        if kind == "walk":
            tgt = Vector(arg); d = tgt - pos; L = d.length
            yaw_t = math.degrees(math.atan2(d.y, d.x)) if L > 1e-4 else yaw
            n = max(1, f1 - f0); rate = (L / max(1e-5, walk_mpf)) / n     # clip frames per scene frame
            seg.append((A["Walk"], f0, f1, max(0.3, rate)))
            dy = ((yaw_t - yaw + 180) % 360) - 180
            for f in range(f0, f1 + 1):
                t = (f - f0) / n; keys[f] = (pos.lerp(tgt, t), yaw + dy * _sm(t * 3))
            pos, yaw = tgt, yaw + dy
        else:
            for f in range(f0, f1 + 1): keys[f] = (pos.copy(), yaw)
            if kind == "peck":
                seg.append((A["BeginPecking"], f0, f0 + 6, 1.0)); k = f0 + 6; i = 0
                while k + 10 <= f1 - 7:
                    seg.append((A["Pecking%d" % (1 + (i + seed) % 3)], k, k + 10, 1.0)); k += 10; i += 1
                seg.append((A["EndPecking"], k, k + 7, 1.0))
            elif kind == "eat":
                seg.append((A["Eating"], f0, f1, 1.0))
            elif kind == "idle" and arg:
                seg.append((A[arg], f0, f1, 1.0))
        for (act, a0, a1, rate) in seg:
            clip0, clip1 = act.frame_range; stp = None
            for tr in tracks:   # the first track with room (blends overlap the neighbours, so they alternate)
                try: stp = tr.strips.new("%s_%d" % (act.name, a0), int(a0) - blend, act); break
                except RuntimeError: continue
            if stp is None: tracks.append(ad.nla_tracks.new()); stp = tracks[-1].strips.new("%s_%d" % (act.name, a0), int(a0) - blend, act)
            _slot(stp, act); ti += 1
            stp.action_frame_start = clip0; stp.action_frame_end = clip1
            stp.scale = 1.0 / rate; stp.repeat = max(0.1, ((a1 - a0) + 2 * blend) * rate / max(1.0, clip1 - clip0))   # ends at a1 + blend
            stp.blend_in = blend; stp.blend_out = blend; stp.extrapolation = "NOTHING"
            log_.append((act.name[4:], a0, a1, round(rate, 2)))
    root.rotation_mode = "XYZ"; ks = sorted(keys)
    for f in frames:
        fk = max([k for k in ks if k <= f] or [ks[0]]); pp, yy = keys[fk]
        root.location = Vector((pp.x, pp.y, gz(pp.x, pp.y))); root.rotation_euler = (0, 0, math.radians(yy))
        root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
        h.setdefault("track", {})[f] = (pp.copy(), yy)
    log("hen %s: walk %.4f m/clip-frame; strips %s" % (h["name"], walk_mpf, log_))
    return h


def _random(seed):
    import random; return random.Random(seed)


def _sm(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def swap_set_hens(names):
    """hide sets.py's procedural hens (root empties hen0..hen6 and everything under them); returns their xy/yaw"""
    out = {}
    for nm in names:
        o = bpy.data.objects.get(nm)
        if o is None: continue
        out[nm] = (Vector(o.location[:2]), math.degrees(o.rotation_euler.z))
        for c in [o] + list(o.children_recursive):
            c.hide_render = True; c.hide_viewport = True
            if c.animation_data: c.animation_data_clear()
    return out


# ---------------------------------------------------------------- birds that actually fly
def make_flock(mat, n, centre, radius, alt, seed=3, size=(0.35, 0.5), name="flyer", coll=None, squash=0.35, alt_var=0.08):
    """n crows wheeling over `centre` (xy): each its own body + two hinged wings (separate objects), so the wings flap.
    Each bird circles on its own radius / height / speed / direction. Key them with fly_flock()."""
    import random; rng = random.Random(seed); sc = bpy.context.scene; coll = coll or sc.collection; B = []
    for k in range(n):
        s = rng.uniform(*size) * 4.0
        root = bpy.data.objects.new("%s%d" % (name, k), None); coll.objects.link(root); root.rotation_mode = "XYZ"
        body = _bird_body("%s%d_body" % (name, k), s, mat); coll.objects.link(body); body.parent = root
        wings = []
        for sy in (-1, 1):
            piv = bpy.data.objects.new("%s%d_wp%d" % (name, k, sy), None); coll.objects.link(piv); piv.parent = root
            piv.location = (0.02 * s, sy * 0.045 * s, 0.025 * s); piv.rotation_mode = "XYZ"
            w = _bird_wing("%s%d_w%d" % (name, k, sy), s, sy, mat); coll.objects.link(w); w.parent = piv
            wings.append((piv, sy))
        B.append(dict(root=root, wings=wings, s=s, R=rng.uniform(0.45, 1.0) * radius, z=alt * rng.uniform(1 - alt_var, 1 + alt_var), sq=squash,
                      w=rng.choice((-1, 1)) * rng.uniform(0.25, 0.45), a0=rng.uniform(0, 6.283), hz=rng.uniform(3.0, 5.0),
                      ph=rng.uniform(0, 6.283), glide=rng.uniform(0, 6.283), cx=centre[0] + rng.uniform(-0.3, 0.3) * radius,
                      cy=centre[1] + rng.uniform(-0.3, 0.3) * radius, drift=Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.1, 0.1)))))
    return B


def flock_pos(b, f, fps=24):
    t = f / fps; a = b["a0"] + b["w"] * t; c = Vector((b["cx"], b["cy"])) + b["drift"] * t
    return Vector((c.x + b["R"] * math.cos(a), c.y + b["sq"] * b["R"] * math.sin(a), b["z"] + 0.3 * math.sin(t * 0.7 + b["ph"]))), a


def fly_flock(B, frames, fps=24):
    """key every bird every frame: circling (rad/s w) + drift, banked into the turn, wingbeats at 3-5 Hz each with its own
    phase, a short glide (wings held in a shallow V) every ~4 s, and a bob that follows the downstroke"""
    for b in B:
        root = b["root"]
        for f in frames:
            t = f / fps; p, a = flock_pos(b, f, fps)
            sgn = 1 if b["w"] > 0 else -1; yaw = math.atan2(sgn * b["sq"] * math.cos(a), -sgn * math.sin(a))   # along the (squashed) circle
            g = 0.5 + 0.5 * math.cos(t * 1.55 + b["glide"]); glide = max(0.0, (g - 0.82) / 0.18)
            ph = 2 * math.pi * b["hz"] * t + b["ph"]
            flap = (1 - glide) * math.sin(ph) + glide * 0.35
            bob = -0.05 * b["s"] * (1 - glide) * math.sin(ph + 0.6)
            root.location = (p.x, p.y, p.z + bob)
            root.rotation_euler = (sgn * 0.35 * (1 - 0.3 * glide), 0.05 * math.sin(ph), yaw)
            root.keyframe_insert("location", frame=f); root.keyframe_insert("rotation_euler", frame=f)
            for piv, sy in b["wings"]:
                piv.rotation_euler = (sy * (0.15 + 0.75 * flap), 0.0, 0.0); piv.keyframe_insert("rotation_euler", frame=f)


def _bird_body(name, s, mat):
    import bmesh
    bm = bmesh.new()
    def ell(c, r, segs=10, rings=6):
        m = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
        for v in m["verts"]: v.co = Vector((c[0] + v.co.x * r[0], c[1] + v.co.y * r[1], c[2] + v.co.z * r[2]))
    ell((0, 0, 0), (0.16 * s, 0.05 * s, 0.045 * s))
    ell((0.15 * s, 0, 0.03 * s), (0.05 * s, 0.038 * s, 0.038 * s))
    ell((0.21 * s, 0, 0.022 * s), (0.035 * s, 0.012 * s, 0.01 * s), 6, 4)
    v0 = bm.verts.new((-0.12 * s, 0, 0.0)); v1 = bm.verts.new((-0.27 * s, -0.06 * s, -0.005 * s)); v2 = bm.verts.new((-0.27 * s, 0.06 * s, -0.005 * s))
    bm.faces.new((v0, v1, v2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return bpy.data.objects.new(name, me)


def _bird_wing(name, s, sy, mat):
    """a swept wing from the shoulder pivot out along +-Y: a broad inner panel and a narrower tip"""
    import bmesh
    bm = bmesh.new()
    P = [(0.06, 0.0), (0.07, 0.16), (0.03, 0.30), (-0.03, 0.40), (-0.09, 0.36), (-0.10, 0.22), (-0.07, 0.0)]
    vs = [bm.verts.new((x * s, sy * y * s, 0.0)) for x, y in P]
    bm.faces.new(vs if sy > 0 else list(reversed(vs)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    md = o.modifiers.new("thick", "SOLIDIFY"); md.thickness = 0.008 * s
    return o


def remove_static_flyers(obj_name="crows", min_z=8.0):
    """sets.yard_life builds ALL its crows into one mesh: delete the flying ones (verts above min_z), keep the perched
    ones on the cornices. Returns how many verts went."""
    import bmesh
    o = bpy.data.objects.get(obj_name)
    if o is None or o.type != "MESH": return 0
    me = o.data.copy(); o.data = me
    bm = bmesh.new(); bm.from_mesh(me); M = o.matrix_world
    kill = [v for v in bm.verts if (M @ v.co).z > min_z]; n = len(kill)
    bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(me); bm.free()
    return n
