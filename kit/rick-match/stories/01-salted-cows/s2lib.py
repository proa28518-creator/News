"""S2 helpers (DIRECTION_S2_V1.md). Nothing in r4lib / sets is changed - copies live here.
- ranch_path_keys(): 1b's FlowCamL keys read from anim_r4_ranch.py's shot-C block (so a 1b re-key is picked up)
- s2_path(): the ONE S2 camera in town coordinates (corral keys + D), f0 = 1b's last key, v0 = 1b's end velocity
- S2Path: FlowCamL with the lens also carrying an incoming velocity at f0 (no zoom stop-start at the seam)
- cloud_bank(): camera-parented painted cloud cards, emission, identical in both renders (the f38 join hides in it)
- prop_card(): a held-prop card (painted PNG) kept exactly parallel to the camera; soft_card(): dust puffs
- cam_rows(): rotation / translation / top-of-frame per frame from a path (the s1b camera check)"""
import bpy, os, re, math
from mathutils import Vector, Quaternion, Matrix

D = Vector((-4.55, 4.30, 0.0))            # corral -> town offset at the cloud join (town = corral + D)
FPS = 24


def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def smoother(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)
def lerp(a, b, t): return a + (b - a) * t


def ranch_path_keys(here):
    """the shot-C FlowCamL keys of anim_r4_ranch.py: [(f, loc, at, lens)]"""
    src = open(os.path.join(here, "anim_r4_ranch.py"), encoding="utf-8").read()
    i = src.index("FlowCamL(", src.index("else:", src.index('if SHOT == "B":\n    PATH')))
    j = src.index("])", i)
    blk = src[i:j + 2]
    num = r"-?\d+(?:\.\d+)?"
    pat = re.compile(r"\(\s*(\d+)\s*,\s*\(\s*(%s)\s*,\s*(%s)\s*,\s*(%s)\s*\)\s*,\s*\(\s*(%s)\s*,\s*(%s)\s*,\s*(%s)\s*\)\s*,\s*(%s)\s*\)" % ((num,) * 7))
    keys = [(int(m.group(1)), Vector([float(m.group(k)) for k in (2, 3, 4)]), Vector([float(m.group(k)) for k in (5, 6, 7)]), float(m.group(8))) for m in pat.finditer(blk)]
    if len(keys) < 3: raise RuntimeError("could not read 1b's PATH keys")
    return keys


class S2Path:
    """FlowCamL (cubic Hermite, Catmull-Rom tangents, lens on the same Hermite) + incoming velocities for loc, at AND lens"""
    def __init__(self, keys, v0=None, lv0=None):
        self.k = [(float(f), Vector(l), Vector(a), float(n)) for f, l, a, n in keys]; self.v0 = v0; self.lv0 = lv0
    def _tan(self, j, comp):
        K = self.k; t = [k[0] for k in K]; P = [k[comp] for k in K]
        if j == 0:
            if comp in (1, 2) and self.v0 is not None: return Vector(self.v0[comp - 1])
            if comp == 3 and self.lv0 is not None: return self.lv0
            return (P[1] - P[0]) / (t[1] - t[0])
        if j == len(K) - 1: return (P[j] - P[j - 1]) / (t[j] - t[j - 1])
        return (P[j + 1] - P[j - 1]) / (t[j + 1] - t[j - 1])
    def at(self, f):
        K = self.k
        if f <= K[0][0]:   # before f0: extrapolate along the incoming velocity (not used by S2 frames >= 1)
            d = f - K[0][0]; return K[0][1] + self._tan(0, 1) * d, K[0][2] + self._tan(0, 2) * d, K[0][3] + self._tan(0, 3) * d
        if f >= K[-1][0]: return K[-1][1].copy(), K[-1][2].copy(), K[-1][3]
        i = max(j for j in range(len(K) - 1) if K[j][0] <= f)
        t0, t1 = K[i][0], K[i + 1][0]; h = t1 - t0; u = (f - t0) / h
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
        o = [K[i][c] * h00 + self._tan(i, c) * (h10 * h) + K[i + 1][c] * h01 + self._tan(i + 1, c) * (h11 * h) for c in (1, 2, 3)]
        return o[0], o[1], o[2]
    def key_camera(self, cam, frames, shift=None):
        cam.rotation_mode = "QUATERNION"
        for f in frames:
            l, a, n = self.at(f)
            if shift is not None: l = l - shift; a = a - shift
            cam.location = l; cam.rotation_quaternion = (a - l).to_track_quat("-Z", "Y"); cam.data.lens = n
            cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)


def V(*a): return Vector(a)


CORRAL_KEYS = [(12, V(1.36, -5.66, 2.00), V(1.08, -3.10, 1.50), 30.5),   # f12 look-at z 1.50 (sheet note: 1.42 -> 1.50 softens the f10 flow)
               (24, V(1.45, -6.90, 3.55), V(1.30, 1.00, 0.60), 27.0),
               (34, V(1.62, -7.85, 5.35), V(2.20, 10.0, 0.45), 24.5)]
TOWN_KEYS = [(40, V(-2.70, -3.00, 5.95), V(-0.60, 11.5, 0.35), 24.5),
             (50, V(-2.15, -0.90, 4.75), V(-0.45, 8.4, 0.45), 25.0),
             (60, V(-1.70, 1.45, 3.20), V(-0.85, 7.0, 0.95), 25.5),
             (69, V(-0.90, 3.55, 1.85), V(-0.25, 6.8, 1.25), 25.5),
             (75, V(-0.25, 4.00, 1.68), V(0.55, 7.2, 1.35), 25.5),
             (80, V(0.39, 4.23, 1.60), V(1.45, 7.50, 1.30), 25.5),
             (86, V(0.59, 4.85, 1.54), V(1.45, 7.50, 1.30), 26.3),
             (92, V(0.75, 5.35, 1.50), V(1.45, 7.50, 1.30), 27.1),
             (98, V(0.88, 5.76, 1.46), V(1.45, 7.50, 1.30), 27.9),
             (104, V(0.99, 6.09, 1.43), V(1.45, 7.50, 1.30), 28.7),
             (110, V(1.08, 6.36, 1.41), V(1.45, 7.50, 1.30), 29.5),
             (114, V(1.13, 6.51, 1.39), V(1.45, 7.50, 1.30), 30.0)]


def s2_path(here):
    """-> (S2Path in town coords, info). Keys: f0 = 1b's last key + D (velocity carried), f12-34 corral + D, f40-114 town."""
    K = ranch_path_keys(here); (fa, la, aa, na), (fb, lb, ab, nb) = K[-2], K[-1]
    dt = float(fb - fa); v0 = ((lb - la) / dt, (ab - aa) / dt); lv0 = (nb - na) / dt
    keys = [(0, lb + D, ab + D, nb)] + [(f, l + D, a + D, n) for f, l, a, n in CORRAL_KEYS] + TOWN_KEYS
    return S2Path(keys, v0, lv0), dict(b1_last=(fb, tuple(round(x, 3) for x in lb), tuple(round(x, 3) for x in ab), nb), v0=[tuple(round(x, 4) for x in v) for v in v0], lv0=round(lv0, 4), b1_keys=len(K))


# ---------------------------------------------------------------- materials
def lin(h):
    h = h.lstrip("#"); return tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4))


def cam_only(o):
    for at_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(o, at_, False)


def plane_mesh(name, w, h, cx=0.0, cy=0.0):
    me = bpy.data.meshes.new(name); x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    me.from_pydata([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    return me


def emit_sprite_mat(name, img=None, box=None):
    """emission x tint x strength, alpha = image alpha (or a soft box) x opacity. Node values A (opacity), S (strength),
    T (tint RGB) are set per frame by the caller."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    A = N.new("ShaderNodeValue"); A.name = "A"; A.outputs[0].default_value = 1.0
    Sx = N.new("ShaderNodeValue"); Sx.name = "S"; Sx.outputs[0].default_value = 1.0
    T = N.new("ShaderNodeRGB"); T.name = "T"; T.outputs[0].default_value = (1, 1, 1, 1)
    em = N.new("ShaderNodeEmission"); Lk(Sx.outputs[0], em.inputs["Strength"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    if img is not None:
        tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.extension = "CLIP"
        Lk(tx.outputs["Color"], [x for x in mul.inputs if x.identifier == "A_Color"][0]); alpha = tx.outputs["Alpha"]
    else:   # the soft-edged backing: a box whose edges fade over the outer `box` fraction, cloudy noise inside
        tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["UV"], sep.inputs[0])
        def edge(sock):
            a1 = N.new("ShaderNodeMath"); a1.operation = "SUBTRACT"; a1.inputs[0].default_value = 0.5; Lk(sock, a1.inputs[1])
            a2 = N.new("ShaderNodeMath"); a2.operation = "ABSOLUTE"; Lk(a1.outputs[0], a2.inputs[0])
            mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.5; mr.inputs["From Max"].default_value = 0.5 - box
            mr.interpolation_type = "SMOOTHSTEP"; Lk(a2.outputs[0], mr.inputs["Value"]); return mr.outputs[0]
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; Lk(edge(sep.outputs["X"]), mm.inputs[0]); Lk(edge(sep.outputs["Y"]), mm.inputs[1])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6.0; Lk(tc.outputs["UV"], nz.inputs["Vector"])
        cr = N.new("ShaderNodeMapRange"); cr.inputs["To Min"].default_value = 0.78; cr.inputs["To Max"].default_value = 1.12; Lk(nz.outputs["Fac"], cr.inputs["Value"])
        Lk(cr.outputs[0], [x for x in mul.inputs if x.identifier == "A_Color"][0]); alpha = mm.outputs[0]
    Lk(T.outputs[0], [x for x in mul.inputs if x.identifier == "B_Color"][0]); Lk(mul.outputs[2], em.inputs["Color"])
    am = N.new("ShaderNodeMath"); am.operation = "MULTIPLY"; Lk(alpha, am.inputs[0]); Lk(A.outputs[0], am.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); Lk(am.outputs[0], ms.inputs[0]); Lk(tr.outputs[0], ms.inputs[1]); Lk(em.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); Lk(ms.outputs[0], out.inputs["Surface"])
    return m


def set_sprite(m, a=None, s=None, tint=None):
    N = m.node_tree.nodes
    if a is not None: N["A"].outputs[0].default_value = a
    if s is not None: N["S"].outputs[0].default_value = s
    if tint is not None: N["T"].outputs[0].default_value = tuple(tint[:3]) + (1.0,)


# ---------------------------------------------------------------- the camera-only cloud bank
CB_BLUE, CB_GOLD = lin("#8a9ad8"), lin("#ffe6b8")


class CloudBank:
    """painted cloud cards parented to the camera at 1.6-5 m. They drift in from the top and both sides from f30, cover
    the frame f35-40 (the soft-edged backing card's core covers it all), colour moon-blue -> morning cream-gold f34-40,
    part f40-48 by sliding out sideways and down (never a fade), wisps through the top third until f54.
    Emission only, shadeless; strength divided by 2^exposure so both renders give the same pixels."""
    def __init__(self, cam, root):
        self.cam = cam; self.cards = []; sc = bpy.context.scene; col = sc.collection
        def add(name, w, h, mat, home, din, dout, ain, aout, d):
            o = bpy.data.objects.new(name, plane_mesh(name, w, h)); o.data.materials.append(mat); col.objects.link(o); cam_only(o)
            o.parent = cam; o.matrix_parent_inverse = Matrix.Identity(4)
            self.cards.append(dict(o=o, m=mat, home=Vector(home), din=Vector(din), dout=Vector(dout), ain=ain, aout=aout, d=d)); return o
        # backing: 9 x 9 m at 3.2 m (the frame at 24.5 mm is +-2.35 x +-1.33 m there); slides down from above, leaves downward
        add("cb_back", 9.0, 9.0, emit_sprite_mat("cb_back_m", None, 0.22), (0, 0, -3.2), (0, 9.5, 0), (0, -10.5, 0), (30.5, 35.0), (40.0, 47.0), 3.2)
        sp = [("cloudsoft3_A.png", 4.2, (-0.9, 1.0, -2.6), (-6, 2, 0), (-7, -2, 0), (30.0, 34.5), (40.0, 46.5)),
              ("cloudsoft4_B.png", 3.6, (1.0, 0.6, -2.3), (6, 2.5, 0), (7, -1, 0), (30.5, 35.0), (40.5, 47.0)),
              ("cloudsoft3_C.png", 3.8, (-0.6, -0.9, -2.0), (-5, -1, 0), (-6, -3, 0), (31.0, 35.0), (41.0, 47.5)),
              ("cloudsoft4_D.png", 3.4, (0.8, -1.2, -1.8), (5, -2, 0), (6, -4, 0), (31.0, 35.0), (40.5, 47.0)),
              ("cloudsoft2_A.png", 3.0, (0.0, 1.6, -1.7), (0, 4, 0), (-6, 1, 0), (30.0, 34.0), (42.0, 48.0)),
              ("cloudsoft2_C.png", 2.6, (-0.4, 0.2, -1.6), (-5, 0.5, 0), (5, -3, 0), (31.5, 35.0), (40.0, 46.0)),
              ("cloudsoft_B.png", 3.2, (0.5, 0.0, -2.9), (5, 0.5, 0), (-5, -4, 0), (31.5, 35.0), (41.0, 47.0))]
        for i, (png, w, home, din, dout, ain, aout) in enumerate(sp):
            fp = os.path.join(root, "sprites", png)
            if not os.path.exists(fp): continue
            img = bpy.data.images.load(fp, check_existing=True); iw, ih = img.size
            add("cb_%d" % i, w, w * ih / max(1, iw), emit_sprite_mat("cb_m%d" % i, img), home, din, dout, ain, aout, -home[2])
        # wisps through the top third after the parting (f44-54): small, drifting across, then gone off the side
        for i, (png, y, x0, x1) in enumerate((("cloudsoft3_B.png", 1.05, -2.6, 2.8), ("cloudsoft4_A.png", 0.85, 2.4, -2.8))):
            fp = os.path.join(root, "sprites", png)
            if not os.path.exists(fp): continue
            img = bpy.data.images.load(fp, check_existing=True); iw, ih = img.size
            o = add("cb_w%d" % i, 2.2, 2.2 * ih / max(1, iw), emit_sprite_mat("cb_wm%d" % i, img), (x0, y, -2.4), (0, 0, 0), (x1 - x0, 0, 0), (0, 0), (44.0 + 2 * i, 56.0 + 2 * i), 2.4)
            self.cards[-1]["wisp"] = True
    def update(self, f):
        ex = bpy.context.scene.view_settings.exposure; k = 2.0 ** (-ex)
        t = smoother((f - 34.0) / 6.0); tint = [CB_BLUE[i] + (CB_GOLD[i] - CB_BLUE[i]) * t for i in range(3)]
        st = (0.42 + (1.05 - 0.42) * t) * k
        for c in self.cards:
            o = c["o"]
            if c.get("wisp"):
                a0, a1 = c["aout"]; u = (f - a0) / (a1 - a0); on = 0.0 <= u <= 1.0
                o.hide_render = not on
                if on: o.location = c["home"] + c["dout"] * u
                set_sprite(c["m"], 0.8, st, tint); continue
            a0, a1 = c["ain"]; b0, b1 = c["aout"]
            if f < a0 or f > b1 + 0.5: o.hide_render = True; continue
            o.hide_render = False
            pin = 1.0 - smoother((f - a0) / (a1 - a0)); pout = (max(0.0, (f - b0) / (b1 - b0))) ** 1.6   # parting accelerates away
            o.location = c["home"] + c["din"] * pin + c["dout"] * pout
            set_sprite(c["m"], 1.0, st, tint)
    def covered(self, f):
        return 35 <= f <= 40


# ---------------------------------------------------------------- held-prop cards (exactly parallel to the camera)
class PropCard:
    """a painted prop on a camera-parallel plane. place(anchor_world, angle_deg, flip) puts the image point `pivot` (uv) on
    the anchor and spins the card in the image plane by angle (0 = the image's own up is screen up)."""
    def __init__(self, name, png, w_m, key, pivot=(0.5, 0.5), kw=None, alts=()):
        import flatshade
        img = bpy.data.images.load(png, check_existing=True); iw, ih = img.size; h_m = w_m * ih / max(1, iw)
        self.w, self.h = w_m, h_m; self.pivot = pivot
        cx = (0.5 - pivot[0]) * w_m; cy = (0.5 - pivot[1]) * h_m
        me = plane_mesh(name, w_m, h_m, cx, cy)
        k_ = dict(emit=1.05, lo=0.42, hi=1.25, lit=0.5, sat=1.3, val=1.04); k_.update(kw or {})
        self.mats = {"": flatshade.card_material(name, png, None, key, **k_)}
        for tag, p2 in alts: self.mats[tag] = flatshade.card_material(name + "_" + tag, p2, None, key, **k_)
        me.materials.append(self.mats[""])
        self.o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.o); self.o.rotation_mode = "QUATERNION"
        self.o.visible_glossy = True
    def look(self, tag=""):
        m = self.mats.get(tag) or self.mats[""]
        if self.o.data.materials[0] is not m: self.o.data.materials[0] = m
    def place(self, cam, anchor, angle=0.0, sx=1.0, sy=1.0, toward=0.0):
        q = cam.matrix_world.to_quaternion()
        self.o.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(angle))
        p = Vector(anchor)
        if toward: p = p + (cam.matrix_world.translation - p).normalized() * toward
        self.o.location = p; self.o.scale = (sx, sy, 1.0)


def soft_mat(name, col, strength):
    """a soft round puff (spherical gradient over the card's UV square), opacity node A, emission + a little diffuse look"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    va = N.new("ShaderNodeValue"); va.name = "A"; va.outputs[0].default_value = 0.0
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2, 2, 2); mp.inputs["Location"].default_value = (-1, -1, 0)
    gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; Lk(tc.outputs["UV"], mp.inputs["Vector"]); Lk(mp.outputs["Vector"], gr.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0; Lk(tc.outputs["UV"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; Lk(gr.outputs["Fac"], mx.inputs[0]); Lk(nz.outputs["Fac"], mx.inputs[1])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.3; Lk(mx.outputs[0], pw.inputs[0])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; Lk(pw.outputs[0], mu.inputs[0]); Lk(va.outputs[0], mu.inputs[1])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; em.inputs["Color"].default_value = tuple(lin(col)) + (1.0,)
    df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = tuple(lin(col)) + (1.0,)
    ad = N.new("ShaderNodeAddShader"); Lk(em.outputs[0], ad.inputs[0]); Lk(df.outputs[0], ad.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); Lk(mu.outputs[0], ms.inputs[0]); Lk(tr.outputs[0], ms.inputs[1]); Lk(ad.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); Lk(ms.outputs[0], out.inputs["Surface"]); return m


# ---------------------------------------------------------------- checks
def cam_rows(path_at, f0, f1, shift=None):
    rows = []
    def q_of(f):
        l, a, n = path_at(f)
        return l, (a - l).to_track_quat("-Z", "Y"), n
    for f in range(f0, f1 + 1):
        l, q, n = q_of(f); fw = q @ Vector((0, 0, -1)); half_v = math.atan(18.0 / n); hfov = 2 * math.atan(10.125 / n)
        top = q @ Vector((0, math.tan(half_v), -1)).normalized(); el_top = math.degrees(math.asin(max(-1, min(1, top.z))))
        l2, q2, _ = q_of(f + 1); fw2 = q2 @ Vector((0, 0, -1))
        rot = math.acos(max(-1, min(1, fw.dot(fw2)))) / hfov * FPS; tr_ = (l2 - l).length * FPS
        pitch = math.degrees(math.asin(max(-1, min(1, fw.z))))
        rows.append(dict(f=f, rot_fws=round(rot, 3), trans_ms=round(tr_, 3), top_el=round(el_top, 1), z=round(l.z, 2), pitch=round(pitch, 1)))
    return rows


def card_angle_deg(o, cam):
    """angle between a card's normal (local Z) and the camera's view axis, degrees (0 = exactly parallel)"""
    z1 = (o.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized(); z2 = (cam.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    return math.degrees(math.acos(max(-1.0, min(1.0, abs(z1.dot(z2))))))
