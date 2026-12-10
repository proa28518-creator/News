"""Clip A shared pieces (2026-12-02): the giant salt mounds and how they shrink over the night, the herd ring round them
(no interpenetration), the locked aerial camera, the rising moon and the time-lapse clouds. Used by the sunset aerial
(clipA_sunset.py) and the night layer (clipA_night.py, injected into anim_r4_s1b3.py), so both layers match exactly.
Times are absolute seconds of the short (1b f1 = 9.0 s, 1a f1 = 0.0 s)."""
import bpy, os, math, random
from mathutils import Vector

FPS = 24
MOUNDS = [(-1.0, 11.5, 3.4, 2.8, 41), (7.5, 7.0, 2.7, 2.2, 42), (-9.5, 8.0, 2.8, 2.3, 43)]   # x, y, radius, height, seed
A_LOC = Vector((0.5, -17.0, 14.0)); A_AT = Vector((-0.5, 9.0, 5.5)); A_LENS = 22.0          # the locked aerial (storyboard v5)
T_LOCK = 9.71        # the aerial is locked from here
T_LAPSE = (9.75, 11.68)   # "All night they bellowed and licked everything."
T_PUSH = (11.68, 12.54)   # push down on "Even the cowhands"


def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def mk(t):
    """mound scale over the night: full until the time-lapse, licked down to 0.3 by its end, 0.26 by the end of the shot"""
    if t <= T_LAPSE[0]: return 1.0
    if t <= T_LAPSE[1]: return 1.0 - 0.7 * smooth((t - T_LAPSE[0]) / (T_LAPSE[1] - T_LAPSE[0]))
    return 0.3 - 0.04 * smooth((t - T_LAPSE[1]) / 1.8)


def lapse_speed(t):
    """how fast the world clock runs (1 = real time): x14 through the time-lapse, easing in and out over 0.3 s"""
    a, b = T_LAPSE
    k = smooth((t - (a - 0.15)) / 0.3) * (1 - smooth((t - (b - 0.15)) / 0.3))
    return 1.0 + 13.0 * k


def lapse_clock(t, t0):
    """integrated world time from t0 to t (seconds of world time), for skies and clouds"""
    n = max(1, int(abs(t - t0) * 48)); dt = (t - t0) / n
    return sum(lapse_speed(t0 + (i + 0.5) * dt) * dt for i in range(n))


def build_mounds(gz, t_of_frame, frames, salt_mat=None, S=None):
    """the three mounds (each a main heap + two slumped satellites), scale keyed every frame from mk(t)"""
    objs = []
    for i, (x, y, r, h, sd) in enumerate(MOUNDS):
        rm = random.Random(sd)
        for j, (dx, dy, kr, kh) in enumerate(((0, 0, 1.0, 1.0), (0.45, -0.35, 0.62, 0.55), (-0.5, -0.1, 0.55, 0.45))):
            ox, oy = x + dx * r, y + dy * r
            o = S.salt_pile((0, 0, -0.05), r * kr, h * kh, seed=sd * 10 + j, name="mound%d_%d" % (i, j)); o.location = (ox, oy, gz(ox, oy) - 0.08)
            o.rotation_euler = (0, 0, rm.uniform(0, 6.28)); objs.append(o)
    for f in frames:
        k = mk(t_of_frame(f))
        for o in objs: o.scale = (k ** 0.5, k ** 0.5, k); o.keyframe_insert("scale", frame=f)
    return objs


def ring_slots(keep_out=(), seed=7):
    """heads-in standing spots round the full-size mounds; each cow a 2.9 m segment (1.0 behind origin, 1.9 ahead, head
    at +x), kept 0.85 m from every other cow and its rump out of the other mounds. keep_out: [(Vector, radius)]"""
    rr = random.Random(seed); slots = []
    for (x, y, r, h, sd) in MOUNDS:
        n = int(round(2 * math.pi * (r + 1.3) / 1.25))
        for k in range(n): slots.append((x, y, r + 1.25 + rr.uniform(-0.15, 0.25), 2 * math.pi * k / n + rr.uniform(-0.12, 0.12)))
    rr.shuffle(slots)
    def seg(px, py, yaw):
        f = Vector((math.cos(yaw), math.sin(yaw), 0)); o_ = Vector((px, py, 0)); return [o_ + f * (-1.0 + 2.9 * i / 6) for i in range(7)]
    out = []; placed = []
    for (x, y, rad, th) in slots:
        px, py = x + rad * math.cos(th), y + rad * math.sin(th); yaw = math.atan2(y - py, x - px); sg = seg(px, py, yaw)
        if any(min((p - q).length for p in sg for q in s2) < 0.85 for s2 in placed): continue
        if any(math.hypot(sg[0].x - mx, sg[0].y - my) < mr + 0.3 for (mx, my, mr, _h, _s) in MOUNDS): continue
        if any(min((p - Vector((c.x, c.y, 0))).length for p in sg) < kr for c, kr in keep_out): continue
        placed.append(sg); out.append((px, py, yaw))
    return out


def screen_dir(cam_loc, cam_at, lens, u, v):
    """world direction through screen point (u, v in 0..1) of the aerial camera (portrait, sensor fit = height)"""
    q = (cam_at - cam_loc).to_track_quat("-Z", "Y"); R = q.to_matrix(); tv = 18.0 / lens; th = tv * 9 / 16
    return (R @ Vector(((u - 0.5) * 2 * th, (v - 0.5) * 2 * tv, -1.0))).normalized()


def moon_rise(md, t_of_frame, frames):
    """the moon disc climbs from behind the hills to the top right during the time-lapse (keyed every frame)"""
    for f in frames:
        t = t_of_frame(f); k = smooth((t - (T_LAPSE[0] - 0.2)) / (T_LAPSE[1] - T_LAPSE[0] + 0.2))
        u = 0.80 - 0.08 * k; v = 0.50 + 0.36 * k
        md.location = A_LOC + screen_dir(A_LOC, A_AT, A_LENS, u, v) * 640.0; md.keyframe_insert("location", frame=f)


def clouds(sc, root, t_of_frame, frames, night=True, k_em=0.9):
    """moonlit cloud cards far out, square to the aerial lens, racing left during the time-lapse (world clock)"""
    specs = (("cloud_A.png", 0.25, 0.80, 260), ("cloud_B.png", 0.62, 0.92, 200), ("cloud_C.png", 0.40, 0.70, 170), ("cloud_D.png", 0.85, 0.74, 190), ("cloud_B.png", 1.15, 0.84, 220), ("cloud_A.png", 1.45, 0.76, 240))
    q = (A_AT - A_LOC).to_track_quat("-Z", "Y"); objs = []
    for k, (sp, u, v, w_) in enumerate(specs):
        img = bpy.data.images.load(os.path.join(root, "sprites", sp), check_existing=True); ar = img.size[1] / img.size[0]
        me = bpy.data.meshes.new("clipA_cloud%d" % k); hw, hh = w_ / 2, w_ * ar / 2
        me.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [(0, 1, 2, 3)]); me.uv_layers.new()
        for li, uv in zip(me.uv_layers[0].data, ((0, 0), (1, 0), (1, 1), (0, 1))): li.uv = uv
        mt = bpy.data.materials.new("clipA_cloudmat%d" % k); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear()
        ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img; em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes.new("ShaderNodeOutputMaterial"); em.inputs["Strength"].default_value = k_em
        nt.links.new(ti.outputs["Color"], em.inputs["Color"]); nt.links.new(ti.outputs["Alpha"], mx.inputs["Fac"])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        me.materials.append(mt); o = bpy.data.objects.new("clipA_cloud%d" % k, me); sc.collection.objects.link(o)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = q; o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
        t0 = t_of_frame(frames[0])
        for f in frames:
            du = -0.045 * lapse_clock(t_of_frame(f), t0)   # 0.045 frame widths per world second -> ~1.2 widths over the night
            o.location = A_LOC + screen_dir(A_LOC, A_AT, A_LENS, u + du, v) * 560.0; o.keyframe_insert("location", frame=f)
        objs.append(o)
    return objs
