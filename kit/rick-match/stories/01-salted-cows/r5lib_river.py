"""r5 RIVER helpers (2026-12-02 overnight build, section `river`, VO 26.21-35.92 s).
Copies of shared pieces, changed here only (the brief: never edit sets.py / r4lib.py / s3lib.py):
  - river_gz_r5 / build_river_r5: sets.build_river (dawn) with a DEEP channel the cows vanish into, the gate lying flat where
    he kicked it (s13 end state), a plank jetty for the people, no frozen instanced cows, and our own animated water.
  - water_mat_r5: always-moving water (4D noise on a keyed clock) + expanding impact rings + steady rings round the floaters
    + a sucking dimple at each straw tip, all on one keyed time value.
  - Splash: an animated cartoon cannonball splash (column + crown + ballistic drops), posed per frame in python.
  - Straw: a red-and-white striped bendy paper straw, rebuilt per frame from the cow's mouth down into the water, with a
    gulp bulge that runs up it.
  - wet_band: the waterline mark (dark wet mud + a pale scum line at the old level) on both banks and the jetty posts."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler, noise

import sets as S
import farm as F
import props_lib as P
import toon_cow as TC

Z0 = -0.55          # the river's starting surface (sets.build_river)
JET = dict(x0=2.55, x1=3.75, y0=3.2, y1=15.5, z=0.16)   # the plank jetty (deck top z); r6: out to y 15.5
STEP = 0.42                                             # r6: the river drops this much on each "drank"
LEVELS = [Z0 - STEP * k for k in range(4)]              # r6: a pale scum line is left at every level it stood at


def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def river_gz_r5(x, y):
    """sets.river_gz with a deep channel (y 10.5-19 at -2.9) past the shallows (y 7-9 at -1.45)"""
    b = 0.15 * S.fbm(x, y, 0.06, 3, 4.0)
    if y < 4: return b
    if y < 7: t = (y - 4) / 3; return b * (1 - t) + (-1.45) * (t * t * (3 - 2 * t))
    sh = -1.45 + 0.12 * S.fbm(x, y, 0.1, 2, 7.0)
    dp = -2.9 + 0.2 * S.fbm(x, y, 0.1, 2, 9.0)
    if y < 9: return sh
    if y < 10.5: t = (y - 9) / 1.5; return sh * (1 - ease(t)) + dp * ease(t)
    if y < 19: return dp
    if y < 23: t = (y - 19) / 4; return dp * (1 - ease(t)) + (-1.5) * ease(t)
    if y < 27: t = (y - 23) / 4; return -1.5 * (1 - t * t * (3 - 2 * t)) + 0.3 * t + b
    return 0.3 + b + max(0, y - 40) * 0.05


def ground_z(x, y):
    """what a foot stands on: the jetty deck where it is, else the ground"""
    if JET["x0"] - 0.02 <= x <= JET["x1"] + 0.02 and JET["y0"] <= y <= JET["y1"]: return JET["z"]
    return river_gz_r5(x, y)


# ================================================================ water
class Water:
    """one material, one keyed clock T (frames). Impact rings: (x, y, f0, amp). Floater rings / straw dimples: centres keyed
    per frame (vector sockets) with amplitude values keyed per frame."""
    def __init__(self, impacts, n_float=0, n_straw=0, deep="#1f4448", shallow="#6a9086"):
        m = bpy.data.materials.new("water_r5"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
        b.inputs["Base Color"].default_value = S.lin(shallow); b.inputs["Roughness"].default_value = 0.025; b.inputs["IOR"].default_value = 1.333
        b.inputs["Transmission Weight"].default_value = 1.0
        self.m = m; self.N = N
        T = N.new("ShaderNodeValue"); T.name = "T"; T.outputs[0].default_value = 1.0; self.T = T
        WA = N.new("ShaderNodeValue"); WA.name = "WAVE"; WA.outputs[0].default_value = 1.0; self.WA = WA   # the general chop's height
        g = N.new("ShaderNodeNewGeometry")
        def mth(op, a, b_=None, c=None):
            n_ = N.new("ShaderNodeMath"); n_.operation = op
            for k_, x in enumerate((a, b_, c)):
                if x is None: continue
                if isinstance(x, (int, float)): n_.inputs[k_].default_value = x
                else: L(x, n_.inputs[k_])
            return n_.outputs[0]
        def vm(op, a, b_=None):
            n_ = N.new("ShaderNodeVectorMath"); n_.operation = op; L(a, n_.inputs[0])
            if isinstance(b_, (tuple, Vector)): n_.inputs[1].default_value = tuple(b_)
            elif b_ is not None: L(b_, n_.inputs[1])
            return n_.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT") else n_.outputs["Vector"]
        self.mth, self.vm = mth, vm
        # always moving: 4D noise drifting downstream (+x) on the clock, plus a slow long swell
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 2.2, 1.0); L(tc.outputs["Object"], mp.inputs["Vector"])
        drift = N.new("ShaderNodeCombineXYZ"); L(mth("MULTIPLY", T.outputs[0], -0.012), drift.inputs[0]); L(drift.outputs[0], mp.inputs["Location"])
        n1 = N.new("ShaderNodeTexNoise"); n1.noise_dimensions = "4D"; n1.inputs["Scale"].default_value = 0.9; n1.inputs["Detail"].default_value = 6
        n1.inputs["Roughness"].default_value = 0.55; L(mp.outputs[0], n1.inputs["Vector"]); L(mth("MULTIPLY", T.outputs[0], 0.03), n1.inputs["W"])
        acc = mth("MULTIPLY", mth("SUBTRACT", n1.outputs["Fac"], 0.5), WA.outputs[0])
        # impact rings: a travelling ring band r = v (T - f0), wavelength 0.45 m, fading with age
        for (x, y, f0, amp) in impacts:
            d = vm("LENGTH", vm("MULTIPLY", vm("SUBTRACT", g.outputs["Position"], (x, y, 0)), (1, 1, 0)))
            age = mth("MAXIMUM", mth("SUBTRACT", T.outputs[0], f0), 0.0)
            R = mth("MULTIPLY", age, 0.16)                       # 3.8 m/s ring speed
            x_ = mth("SUBTRACT", d, R)
            band = mth("EXPONENT", mth("MULTIPLY", mth("MULTIPLY", x_, x_), -1.0 / (0.9 * 0.9)))
            band2 = mth("EXPONENT", mth("MULTIPLY", mth("MULTIPLY", mth("SUBTRACT", d, mth("MULTIPLY", age, 0.07)), mth("SUBTRACT", d, mth("MULTIPLY", age, 0.07))), -1.0 / (0.7 * 0.7)))
            live = mth("GREATER_THAN", T.outputs[0], f0)
            fade = mth("EXPONENT", mth("MULTIPLY", age, -1.0 / 60.0))
            wv = mth("SINE", mth("MULTIPLY", x_, 2 * math.pi / 0.45))
            wv2 = mth("SINE", mth("MULTIPLY", mth("SUBTRACT", d, mth("MULTIPLY", age, 0.07)), 2 * math.pi / 0.3))
            h = mth("MULTIPLY", mth("MULTIPLY", mth("ADD", mth("MULTIPLY", wv, band), mth("MULTIPLY", mth("MULTIPLY", wv2, band2), 0.6)), mth("MULTIPLY", live, fade)), amp)
            acc = mth("ADD", acc, h)
        # floater rings (steady, outward) + straw dimples (inward, fast): centres + amps keyed per frame
        self.float_nodes = []; self.straw_nodes = []
        for kind, n_, lam, spd, fall in (("float", n_float, 0.34, -0.35, 1.2), ("straw", n_straw, 0.12, 0.9, 0.25)):
            for i in range(n_):
                cv = N.new("ShaderNodeCombineXYZ"); cv.name = "%s_c%d" % (kind, i); cv.inputs[0].default_value = 9999.0
                av = N.new("ShaderNodeValue"); av.name = "%s_a%d" % (kind, i); av.outputs[0].default_value = 0.0
                d = vm("LENGTH", vm("MULTIPLY", vm("SUBTRACT", g.outputs["Position"], cv.outputs[0]), (1, 1, 0)))
                ph = mth("ADD", mth("MULTIPLY", d, 2 * math.pi / lam), mth("MULTIPLY", T.outputs[0], spd))
                h = mth("MULTIPLY", mth("MULTIPLY", mth("SINE", ph), mth("EXPONENT", mth("MULTIPLY", d, -1.0 / fall))), av.outputs[0])
                acc = mth("ADD", acc, h)
                (self.float_nodes if kind == "float" else self.straw_nodes).append((cv, av))
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.55; bp.inputs["Distance"].default_value = 0.05
        L(acc, bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
        v = N.new("ShaderNodeVolumeAbsorption"); v.inputs["Color"].default_value = S.lin(deep); v.inputs["Density"].default_value = 1.1
        sc_ = N.new("ShaderNodeVolumeScatter"); sc_.inputs["Color"].default_value = S.lin("#7aa090"); sc_.inputs["Density"].default_value = 0.3
        ad = N.new("ShaderNodeAddShader"); L(v.outputs[0], ad.inputs[0]); L(sc_.outputs[0], ad.inputs[1]); L(ad.outputs[0], N["Material Output"].inputs["Volume"])

    @classmethod
    def bind(cls, m):
        """re-attach to the material after the set cache is reopened (nodes found by name)"""
        self = cls.__new__(cls); self.m = m; N = m.node_tree.nodes; self.N = N
        self.T = N["T"]; self.WA = N["WAVE"]; self.float_nodes = []; self.straw_nodes = []
        for kind, lst in (("float", self.float_nodes), ("straw", self.straw_nodes)):
            i = 0
            while ("%s_c%d" % (kind, i)) in N: lst.append((N["%s_c%d" % (kind, i)], N["%s_a%d" % (kind, i)])); i += 1
        return self

    def set(self, f, wave, floats, straws):
        """f: the clock; floats / straws: [(Vector xy, amp)] (None = off)"""
        self.T.outputs[0].default_value = float(f); self.WA.outputs[0].default_value = wave
        for (cv, av), it in zip(self.float_nodes, floats + [None] * len(self.float_nodes)):
            if it is None: cv.inputs[0].default_value = 9999.0; av.outputs[0].default_value = 0.0; continue
            cv.inputs[0].default_value = it[0].x; cv.inputs[1].default_value = it[0].y; cv.inputs[2].default_value = 0.0; av.outputs[0].default_value = it[1]
        for (cv, av), it in zip(self.straw_nodes, straws + [None] * len(self.straw_nodes)):
            if it is None: cv.inputs[0].default_value = 9999.0; av.outputs[0].default_value = 0.0; continue
            cv.inputs[0].default_value = it[0].x; cv.inputs[1].default_value = it[0].y; cv.inputs[2].default_value = 0.0; av.outputs[0].default_value = it[1]


def water_box(name, x0, x1, y0, y1, z_top, depth, mat, res=(260, 40)):
    """sets.water_box (flat top: the waves are all in the shader so the surface can move on the clock)"""
    bm = bmesh.new(); nx, ny = res; top = []
    for j in range(ny + 1):
        top.append([bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z_top)) for i in range(nx + 1)])
    for j in range(ny):
        for i in range(nx): bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
    ring = [top[0][i] for i in range(nx + 1)] + [top[j][nx] for j in range(1, ny + 1)] + [top[ny][i] for i in range(nx - 1, -1, -1)] + [top[j][0] for j in range(ny - 1, 0, -1)]
    bot = [bm.verts.new((v.co.x, v.co.y, z_top - depth)) for v in ring]
    for k in range(len(ring)): bm.faces.new((ring[(k + 1) % len(ring)], ring[k], bot[k], bot[(k + 1) % len(ring)]))
    bm.faces.new(list(reversed(bot)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    return S.link(bpy.data.objects.new(name, me))


# ================================================================ the waterline mark
def wet_mat():
    m = bpy.data.materials.get("wet_band")
    if m: return m
    m = bpy.data.materials.new("wet_band"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    g = N.new("ShaderNodeNewGeometry"); sx = N.new("ShaderNodeSeparateXYZ"); L(g.outputs["Position"], sx.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 4; L(g.outputs["Position"], nz.inputs["Vector"])
    wob = N.new("ShaderNodeMath"); wob.operation = "MULTIPLY_ADD"; L(nz.outputs["Fac"], wob.inputs[0]); wob.inputs[1].default_value = 0.05; L(sx.outputs["Z"], wob.inputs[2])
    # r6: a pale green-white scum line at EVERY level the river stood at (one per "drank" step); dark glossy wet mud between
    # them; above the first level: transparent
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements; cr.color_ramp.interpolation = "CONSTANT"
    lo = Z0 + 0.025
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = Z0 - 1.2; mr.inputs["From Max"].default_value = Z0 + 0.1; L(wob.outputs[0], mr.inputs["Value"])
    L(mr.outputs["Result"], cr.inputs[0])
    def pos(z): return (z - (Z0 - 1.2)) / 1.3
    e[0].position = 0.0; e[0].color = S.lin("#1c150c")
    e[1].position = pos(LEVELS[-1] + 0.025 - 0.035); e[1].color = S.lin("#20180e")
    for lv in sorted(LEVELS):   # v4: high contrast - near-black wet wood/mud, a bright cream scum line 6 cm tall at each level
        l_ = lv + 0.025
        en = cr.color_ramp.elements.new(pos(l_)); en.color = S.lin("#f4f2c8")
        en2 = cr.color_ramp.elements.new(pos(l_ + 0.06)); en2.color = S.lin("#241a0f" if lv < Z0 - 0.01 else "#7a8a50")
    L(cr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.22; b.inputs["Coat Weight"].default_value = 0.4
    al = N.new("ShaderNodeMath"); al.operation = "LESS_THAN"; L(wob.outputs[0], al.inputs[0]); al.inputs[1].default_value = lo + 0.095
    L(al.outputs[0], b.inputs["Alpha"])
    return m


def wet_band(name, x0, x1, y0, y1, res=0.2):
    """a skin over the bank (2 cm up) where the ground sits between the old level - 1.2 and the old level + 0.06"""
    nx, ny = int((x1 - x0) / res), int((y1 - y0) / res); bm = bmesh.new(); rows = []
    for j in range(ny + 1):
        rows.append([bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, river_gz_r5(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) + 0.02)) for i in range(nx + 1)])
    for j in range(ny):
        for i in range(nx):
            q = (rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])
            zs = [v.co.z for v in q]
            if max(zs) < Z0 - 1.25 or min(zs) > Z0 + 0.12: continue
            bm.faces.new(q)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(wet_mat())
    o = S.link(bpy.data.objects.new(name, me)); o.visible_shadow = False; return o


def jetty():
    """a plank jetty from the near bank out over the shallows (people stand on it); posts down to the bed carry the mark"""
    J = JET; mb = P.MB(); posts = []
    n = int((J["y1"] - J["y0"]) / 0.32)
    for k in range(n):
        P.box(mb, ((J["x0"] + J["x1"]) / 2, J["y0"] + 0.16 + k * 0.32, J["z"] - 0.045), (J["x1"] - J["x0"] + 0.1, 0.29, 0.09), bevel=0.01, grain=0, mi=0, mi_end=1, jitter=0.012, seed=k)
    for sx in (J["x0"] + 0.06, J["x1"] - 0.06):
        P.box(mb, (sx, (J["y0"] + J["y1"]) / 2, J["z"] - 0.16), (0.12, J["y1"] - J["y0"], 0.14), grain=1)
    mb.build("jetty_deck", [S.M_plank("#8a6644", "jetty_wood"), P.endgrain_mat("jetty_end")], None, sharp=40)
    mp = P.MB()
    for yy in [J["y0"] + 1.2 + 1.8 * k for k in range(int((J["y1"] - J["y0"] - 1.6) / 1.8) + 1)] + [J["y1"] - 0.08]:
        for sx in (J["x0"] + 0.05, J["x1"] - 0.05):
            P.tube(mp, (sx, yy, river_gz_r5(sx, yy) - 0.3), (sx, yy, J["z"] + 0.05), 0.09, segs=12); posts.append((sx, yy))
    mp.build("jetty_posts", [S.M_post()], None, sharp=0)
    for (sx, yy) in posts:   # the mark wraps each post
        bm = bmesh.new(); seg = 16; rows = []
        for zz in (Z0 - 1.2, Z0 + 0.07):
            rows.append([bm.verts.new((sx + 0.098 * math.cos(2 * math.pi * i / seg), yy + 0.098 * math.sin(2 * math.pi * i / seg), zz)) for i in range(seg)])
        for i in range(seg): bm.faces.new((rows[0][i], rows[0][(i + 1) % seg], rows[1][(i + 1) % seg], rows[1][i]))
        me = bpy.data.meshes.new("postmark"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(wet_mat())
        o = S.link(bpy.data.objects.new("postmark", me)); o.visible_shadow = False
    return posts


def build_river_r5(cam=None, seed=2):
    """sets.build_river(time="dawn", gate fallen, herd_n=0) copied, with river_gz_r5, our own water + jetty + marks, no
    instanced (frozen) cows. Returns dict(key, gz, sun, water=<Water>, water_obj, posts)"""
    gz = river_gz_r5
    S.sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 1.0, sky_only=(1.05, 1.0), sun_az=-72, sat=1.3, grad=("#ffa868", "#ffd2a8", "#8ea4dc"))
    SA = S.sky_sun_az(-72); s = S.sun(SA, 15.0, 9.5, "#ffc078", angle=S.KEY_ANGLE); key = S.key_from_sun(s)
    bpy.context.scene.view_settings.exposure = 0.35
    S.haze((0, 0, 12), (300, 300, 24), 0.0006, "#ffe0b0", 0.75)
    S.sun(SA + 180.0, 22.0, min(3.8, 0.45 * 9.5), "#ffd2a8", angle=55.0, name="front_fill")
    S.mist((0, 14, -0.5), (120, 40, 1.6), 0.02, 1.1, color="#ffffff", scale=0.06, aniso=0.6)
    hc = "#e8b890"
    gm = S.ground_mat("river_ground", [("sparse_grass", "#8a8a46", 3.5, 0.6), ("brown_mud_dry", "#6a5440", 3.0, 0.7), ("rocky_trail", "#5a4a3a", 2.5, 0.7)], haze_col=hc, haze_d=(120, 900, 0.85))
    S.ground("ground", (260, 200), (300, 260), gz, gm, {"g1": lambda x, y: 1.0 if (y < 0 or 3 < y < 27) else max(0, 1 - abs(x) / 4) * (1 if -2 < y < 3 else 0),
                                                     "g2": lambda x, y: 1.0 if 5.5 < y < 24.5 else 0.0}, center=(0, 20))
    hm = S.ground_mat("hills", [("forest_ground_04", "#7a7a46", 8, 0.4)], haze_col=hc, haze_d=(120, 1400, 0.93))
    S.hill_ring("hills", 0, 20, 125, 900, 120, hm, seed=3.0)
    impacts = []   # filled by the caller before build (set W_IMPACTS)
    W = Water(W_IMPACTS, n_float=N_FLOAT, n_straw=N_STRAW)
    wo = water_box("river", -130, 130, 4.8, 25.2, Z0, 3.2, W.m)
    # the fence along y = 0, the gate at x = 0 lying flat toward the river (s13 end state: 86 deg)
    S.fence([(-60 + 4 * k, 0.0) for k in range(15)] + [(-2.0, 0.0)], gz, seed=seed)
    S.fence([(2.0, 0.0)] + [(4 + 4 * k, 0.0) for k in range(15)], gz, seed=seed + 1)
    S.gate((0, 0), 4.0, 0.0, gz, fall=0.0)
    leaf = bpy.data.objects["gate_leaf"]; leaf.rotation_euler = (-math.radians(86.0), 0.0, leaf.rotation_euler.z)
    F.barn((-30.0, 46.0, gz(-30, 46) - 0.1), math.radians(-160)); F.silo((-41.0, 52.0, gz(-41, 52) - 0.1))
    F.windmill((26.0, 40.0, gz(26, 40) - 0.05), math.radians(170), spin=1.1); F.water_tower((48.0, 58.0, gz(48, 58)), 0.3)
    F.farmhouse((8.0, 56.0, gz(8, 56)), math.radians(180)); F.hay((-18.0, 36.0, gz(-18, 36)), 0.6)
    F.barn((-34.0, -34.0, gz(-34, -34) - 0.1), math.radians(20), s=0.9, name="barn_near")
    bmb = P.MB()
    for k in range(26):
        P.box(bmb, (24.0, 4.0 + k * 0.85, 0.35), (2.4, 0.8, 0.09), bevel=0.01, grain=0, mi=0, mi_end=1, jitter=0.01, seed=k)
    for k in range(7):
        for sx in (-1, 1): P.tube(bmb, (24.0 + sx * 1.1, 4.0 + k * 3.6, -3.0), (24.0 + sx * 1.1, 4.0 + k * 3.6, 1.2), 0.1, segs=8)
    for sx in (-1, 1): P.box(bmb, (24.0 + sx * 1.15, 15.0, 1.15), (0.08, 22.2, 0.1), grain=1)
    bmb.build("footbridge", [S.M_plank("#7a5a40", "bridge_wood"), P.endgrain_mat("bridge_end")], None, sharp=40)
    posts = jetty()
    wet_band("wet_near", -40, 40, 4.4, 7.2); wet_band("wet_far", -40, 40, 21.0, 25.2)
    S.scatter_kit("boulder_01", 26, lambda r: (r.uniform(-80, 80), r.choice((r.uniform(3.5, 4.3), r.uniform(25.5, 27)))), gz, (0.3, 1.2), seed=5)
    S.scatter_kit("rock_07", 40, lambda r: (r.uniform(-30, 30), r.choice((r.uniform(4, 6), r.uniform(23, 26.5)))), gz, (0.1, 0.45), seed=6)
    gt = ("#2a3018", "#7a7a38", "#f0c070")
    def banks(r):
        x = r.uniform(-90, 90); y = r.choice((r.uniform(1.5, 4.2), r.uniform(25, 60), r.uniform(-50, -1)))
        if abs(x) < 3.2 and -12 < y < 4.5: return None        # the herd's lane through the gate
        if JET["x0"] - 0.6 < x < JET["x1"] + 0.6 and y > 2.5: return None
        if abs(x - 24) < 2 and 2 < y < 28: return None
        return (x, y)
    S.grass_scatter(1300, banks, gz, gt, (0.35, 0.9), seed=7)
    S.trees(16, lambda r: (r.uniform(-100, 100), r.uniform(-75, -25)), gz, (7, 12), seed=8, leaf="#9aa060")
    S.trees(10, lambda r: (r.uniform(-100, 100), r.uniform(30, 70)), gz, (7, 12), seed=9, leaf="#9aa060")
    S.motes((0, 4, 2.5), (30, 20, 5), 1200, "#ffe6b8", seed=4, emit=0.8)
    S.wagon((-22.5, 33.2, gz(-22.5, 33.2)), math.radians(200), load=0.0, name="wagon_far")
    S.laundry_line((-30.5, 31.0), (-26.0, 33.4), gz, name="laundry_far")
    F.hay((-34.5, 33.5, gz(-34.5, 33.5)), 0.4, s=0.7); F.hay((-15.5, 32.5, gz(-15.5, 32.5)), 2.0, s=0.55)
    return dict(key=key, gz=gz, sun=s, water=W, water_obj=wo, posts=posts)


W_IMPACTS = []; N_FLOAT = 0; N_STRAW = 0


# ================================================================ the cannonball splash
def _foam_mat(name, emit=0.25):
    """v4 (coordinator: "reads as glassy ice"): white foamy spray - matte bright white, a cool blue-grey in the creases,
    soft see-through edges"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.4
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 14.0; nz.inputs["Detail"].default_value = 3
    mx = N.new("ShaderNodeMath"); mx.operation = "MULTIPLY"; L(lw.outputs["Facing"], mx.inputs[0]); L(nz.outputs["Fac"], mx.inputs[1])
    cr = N.new("ShaderNodeValToRGB"); L(mx.outputs[0], cr.inputs[0])
    e = cr.color_ramp.elements; e[0].position = 0.15; e[0].color = S.lin("#ffffff"); e[1].position = 0.6; e[1].color = S.lin("#b8d4de")
    L(cr.outputs["Color"], b.inputs["Base Color"])
    nz2 = N.new("ShaderNodeTexVoronoi"); nz2.inputs["Scale"].default_value = 38.0
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.45; L(nz2.outputs["Distance"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.55; b.inputs["Subsurface Weight"].default_value = 0.4; b.inputs["Subsurface Radius"].default_value = (0.3, 0.35, 0.4)
    al = N.new("ShaderNodeMapRange"); L(lw.outputs["Facing"], al.inputs["Value"]); al.inputs["To Min"].default_value = 1.0; al.inputs["To Max"].default_value = 0.55
    L(al.outputs["Result"], b.inputs["Alpha"])
    b.inputs["Emission Color"].default_value = S.lin("#ffffff"); b.inputs["Emission Strength"].default_value = emit
    try: m.surface_render_method = "BLENDED"
    except Exception: pass
    return m


def _foamify(o, amp):
    """v4: white water is billowy - a subdivision then a cloud-noise push along the normals (re-posed verts churn it)"""
    sd = o.modifiers.new("foam_sub", "SUBSURF"); sd.levels = sd.render_levels = 2
    tx = bpy.data.textures.get("foam_clouds") or bpy.data.textures.new("foam_clouds", "CLOUDS")
    tx.noise_scale = 0.22; tx.noise_depth = 2; tx.noise_basis = "BLENDER_ORIGINAL"
    dp = o.modifiers.new("foam_puff", "DISPLACE"); dp.texture = tx; dp.texture_coords = "GLOBAL"; dp.strength = amp; dp.mid_level = 0.35


class Splash:
    """a cartoon cannonball splash at (x, y) on the water, hit at frame f0 with size s:
    column (tapered spout shooting up ~4.5 s m then slumping), crown (flared ragged ring), drops (ballistic, re-posed per frame)"""
    def __init__(self, name, x, y, f0, s=1.0, seed=1, ndrops=90):
        self.x, self.y, self.f0, self.s = x, y, f0, s; rng = random.Random(seed); self.name = name
        fm = _foam_mat("splash_foam_v4")
        # column: a lathe of rings; per-frame vertex rewrite
        self.seg, self.rows = 18, 12
        me = bpy.data.meshes.new(name + "_col"); bm = bmesh.new()
        V = [[bm.verts.new((0, 0, 0)) for i in range(self.seg)] for j in range(self.rows + 1)]
        for j in range(self.rows):
            for i in range(self.seg): bm.faces.new((V[j][i], V[j][(i + 1) % self.seg], V[j + 1][(i + 1) % self.seg], V[j + 1][i]))
        tip = bm.verts.new((0, 0, 0))
        for i in range(self.seg): bm.faces.new((V[self.rows][i], V[self.rows][(i + 1) % self.seg], tip))
        bm.to_mesh(me); bm.free(); me.materials.append(fm); me.shade_smooth()
        self.col = S.link(bpy.data.objects.new(name + "_col", me)); self.col.visible_shadow = True
        _foamify(self.col, 0.16 * s)
        self.colink = TC.add_ink(self.col, 0.008 * s)
        # crown
        me2 = bpy.data.meshes.new(name + "_crown"); bm = bmesh.new(); self.cseg, self.crows = 40, 4
        V = [[bm.verts.new((0, 0, 0)) for i in range(self.cseg)] for j in range(self.crows + 1)]
        for j in range(self.crows):
            for i in range(self.cseg): bm.faces.new((V[j][i], V[j][(i + 1) % self.cseg], V[j + 1][(i + 1) % self.cseg], V[j + 1][i]))
        bm.to_mesh(me2); bm.free(); me2.materials.append(fm); me2.shade_smooth()
        self.crown = S.link(bpy.data.objects.new(name + "_crown", me2))
        _foamify(self.crown, 0.1 * s)
        self.crink = TC.add_ink(self.crown, 0.006 * s)
        # drops: little blobs (8-vert octahedra) in one mesh
        self.drops = []
        for k in range(ndrops):
            a = rng.uniform(0, 2 * math.pi); out = rng.uniform(0.8, 3.0) * s; up = rng.uniform(3.0, 7.5) * s ** 0.5   # v4: spray falls back near the splash
            self.drops.append((a, out, up, rng.uniform(0.018, 0.045) * s ** 0.7, rng.uniform(-2, 2)))
        vs = []; fs = []
        for k in range(ndrops):
            b0 = len(vs); vs += [(0, 0, 0)] * 6
            fs += [(b0, b0 + 2, b0 + 4), (b0 + 2, b0 + 1, b0 + 4), (b0 + 1, b0 + 3, b0 + 4), (b0 + 3, b0, b0 + 4),
                   (b0 + 2, b0, b0 + 5), (b0 + 1, b0 + 2, b0 + 5), (b0 + 3, b0 + 1, b0 + 5), (b0, b0 + 3, b0 + 5)]
        me3 = bpy.data.meshes.new(name + "_drops"); me3.from_pydata(vs, [], fs); me3.materials.append(fm)
        self.dob = S.link(bpy.data.objects.new(name + "_drops", me3)); self.dob.visible_shadow = False
        self.rng_ph = [rng.uniform(0, 6.28) for _ in range(self.seg)]
        self.row_ph = [rng.uniform(0, 6.28) for _ in range(self.rows + 1)]
        self.lean = (rng.uniform(-0.25, 0.25), rng.uniform(-0.1, 0.35))
        self.hide(True)

    def hide(self, h):
        for o in (self.col, self.colink, self.crown, self.crink, self.dob): o.hide_render = h; o.hide_viewport = h

    def pose(self, f, zw):
        t = f - self.f0; s = self.s
        if t < 0 or t > 44: self.hide(True); return
        self.hide(False)
        # column height: shoots up fast (0-7), hangs, slumps (14-30)
        H = s * (3.6 * ease(t / 6.0) * (1.0 - 0.85 * ease((t - 10.0) / 16.0))) * (1.0 - ease((t - 26) / 10.0))
        R0 = s * (0.38 + 0.22 * ease(t / 10.0) + 0.2 * ease((t - 14) / 20.0))
        P_ = []
        for j in range(self.rows + 1):
            u = j / self.rows; zz = zw - 0.15 + H * u
            lump = 1.0 + 0.32 * math.sin(self.row_ph[j] + 0.35 * t) * (0.4 + u)          # a spout of lumps, not a cone
            r = R0 * (1.0 - 0.7 * u ** 1.2) * lump * (1.0 + 0.3 * ease((t - 10) / 14.0) * u)
            lx = self.lean[0] * H * u * u; ly = self.lean[1] * H * u * u
            for i in range(self.seg):
                a = 2 * math.pi * i / self.seg
                w = 1 + 0.3 * math.sin(3 * a + self.rng_ph[i] + 0.3 * t) * (0.3 + u) + 0.45 * max(0.0, math.sin(5 * a + self.rng_ph[i])) ** 3 * u
                P_.append((self.x + lx + r * w * math.cos(a), self.y + ly + r * w * math.sin(a), zz))
        P_.append((self.x + self.lean[0] * H, self.y + self.lean[1] * H, zw - 0.15 + H * 1.04 + 0.05))
        self.col.data.vertices.foreach_set("co", np.array(P_, dtype=np.float32).ravel()); self.col.data.update()
        # crown: a flared ring rising 1.2 s and opening out, then sinking
        Hc = s * 0.95 * ease(t / 5.0) * (1.0 - ease((t - 8.0) / 14.0)); Rc = s * (0.7 + 1.2 * ease(t / 14.0))
        Q = []
        for j in range(self.crows + 1):
            u = j / self.crows
            for i in range(self.cseg):
                a = 2 * math.pi * i / self.cseg; rag = 0.55 + 1.6 * max(0.0, math.sin(9 * a + self.x * 3.0)) ** 4 * u + 0.25 * math.sin(4 * a + self.y)
                r = Rc * (1 + 0.35 * u * u); Q.append((self.x + r * math.cos(a), self.y + r * math.sin(a), zw - 0.05 + Hc * u * rag))
        self.crown.data.vertices.foreach_set("co", np.array(Q, dtype=np.float32).ravel()); self.crown.data.update()
        # drops: thrown from the rim at t 1-6, ballistic (g = 9.8 m/s^2 -> 0.017 m/frame^2), gone under the surface
        D = []; g = 9.8 / 576.0
        for (a, out, up, r, dl) in self.drops:
            tl = t - 2.0 - dl * 0.5
            if tl < 0: D += [(self.x, self.y, zw - 1.0)] * 6; continue
            vx = out / 24.0 * 1.4; vz = up / 24.0
            cx = self.x + math.cos(a) * (R0 * 0.8 + vx * tl); cy = self.y + math.sin(a) * (R0 * 0.8 + vx * tl)
            cz = zw + 0.3 * s + vz * tl - 0.5 * g * tl * tl
            if cz < zw - 0.05: D += [(self.x, self.y, zw - 1.0)] * 6; continue
            rr = r * (1.0 - 0.5 * min(1.0, tl / 24.0)); vzz = vz - g * tl
            el = max(-2.2, min(2.2, vzz * 6.0))                                   # stretched along the fall: teardrops
            D += [(cx + rr, cy, cz), (cx - rr, cy, cz), (cx, cy + rr, cz), (cx, cy - rr, cz), (cx, cy, cz + rr * (1.2 - min(0.0, el))), (cx, cy, cz - rr * (1.0 + max(0.0, el)))]
        self.dob.data.vertices.foreach_set("co", np.array(D, dtype=np.float32).ravel()); self.dob.data.update()


# ================================================================ the red-and-white paper straw
def straw_mat():
    m = bpy.data.materials.get("straw_rw")
    if m: return m
    m = bpy.data.materials.new("straw_rw"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap"); sp = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sp.inputs[0])
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; L(sp.outputs["X"], a.inputs[0]); a.inputs[1].default_value = 1.0; L(sp.outputs["Y"], a.inputs[2])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L(a.outputs[0], fr.inputs[0])
    st = N.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.47; st.inputs["From Max"].default_value = 0.53; L(fr.outputs[0], st.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L(st.outputs["Result"], mx.inputs["Factor"])
    [x for x in mx.inputs if x.identifier == "A_Color"][0].default_value = S.lin("#d8262a"); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = S.lin("#fbf6ee")
    L(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55; b.inputs["Coat Weight"].default_value = 0.15
    return m


class Straw:
    """per-frame tube along a polyline (mouth -> bend -> water); UV x = turns of the stripe helix along the length"""
    def __init__(self, name, r=0.028, seg=12, n=26):
        self.r, self.seg, self.n = r, seg, n
        bm = bmesh.new(); V = [[bm.verts.new((0, 0, 0)) for i in range(seg)] for j in range(n)]
        for j in range(n - 1):
            for i in range(seg): bm.faces.new((V[j][i], V[j][(i + 1) % seg], V[j + 1][(i + 1) % seg], V[j + 1][i]))
        for row in (V[0], V[-1]): bm.faces.new(row if row is V[-1] else list(reversed(row)))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(straw_mat()); uvl = me.uv_layers.new(); me.shade_smooth()
        self.o = S.link(bpy.data.objects.new(name, me)); self.me = me
        TC.add_ink(self.o, 0.006)
        self.ink = bpy.data.objects[name + "_ink"]

    def show(self, on):
        for o in (self.o, self.ink): o.hide_render = not on; o.hide_viewport = not on

    def pose(self, pts, bulge=None, bend_at=None, bamp=0.85):
        """pts: polyline (world); bulge: arc-length fraction 0..1 of the gulp, or None"""
        P_ = [Vector(p) for p in pts]; Ls = [0.0]
        for a_, b_ in zip(P_, P_[1:]): Ls.append(Ls[-1] + (b_ - a_).length)
        Ltot = max(1e-4, Ls[-1]); Q = []; S_ = []
        for j in range(self.n):
            s_ = Ltot * j / (self.n - 1); k = max(i for i in range(len(Ls) - 1) if Ls[i] <= s_ + 1e-9) if s_ < Ltot else len(Ls) - 2
            u = (s_ - Ls[k]) / max(1e-6, Ls[k + 1] - Ls[k]); Q.append(P_[k].lerp(P_[k + 1], min(1.0, u))); S_.append(s_)
        co = []; uvs = []
        prevN = None
        for j in range(self.n):
            t_ = (Q[min(self.n - 1, j + 1)] - Q[max(0, j - 1)]).normalized()
            nrm = (prevN - t_ * prevN.dot(t_)).normalized() if prevN is not None else t_.orthogonal().normalized()
            prevN = nrm; bnm = t_.cross(nrm)
            r = self.r
            if bulge is not None: r *= 1.0 + bamp * math.exp(-((S_[j] / Ltot - bulge) / 0.06) ** 2)
            if bend_at is not None and abs(S_[j] - bend_at) < 0.05: r *= 1.0 + 0.12 * math.cos(S_[j] * 2 * math.pi / 0.012)   # accordion ribs
            for i in range(self.seg):
                a = 2 * math.pi * i / self.seg; co.append(tuple(Q[j] + (nrm * math.cos(a) + bnm * math.sin(a)) * r))
        self.me.vertices.foreach_set("co", np.array(co, dtype=np.float32).ravel())
        uvl = self.me.uv_layers[0]; vi = np.empty(len(self.me.loops), dtype=np.int32); self.me.loops.foreach_get("vertex_index", vi)
        jj = vi // self.seg; ii = vi % self.seg
        uu = np.array(S_)[np.minimum(jj, self.n - 1)] / 0.05; vv = ii / self.seg
        uvl.data.foreach_set("uv", np.stack([uu, vv], 1).astype(np.float32).ravel())
        self.me.update()


class GulpRing:
    """r6: a ring of river water running up the hero cow's straw on each gulp (a glassy blue torus round the straw)"""
    def __init__(self, name="gulp_ring", R=0.062, r=0.05):
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=24, minor_segments=10)
        o = bpy.context.active_object; o.name = name; bpy.ops.object.shade_smooth(); o.rotation_mode = "QUATERNION"
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.0, 0.62, 1.0, 1.0); b.inputs["Roughness"].default_value = 0.3   # v4: saturated cyan (pale with coat/strong glow)
        b.inputs["Emission Color"].default_value = (0.0, 0.62, 1.0, 1.0); b.inputs["Emission Strength"].default_value = 0.45
        o.data.materials.append(m); self.o = o; self.ink = TC.add_ink(o, 0.008); self.show(False)

    def show(self, on):
        for o in (self.o, self.ink): o.hide_render = not on; o.hide_viewport = not on

    def pose(self, pts, frac, scl=1.0):
        P_ = [Vector(p) for p in pts]; Ls = [0.0]
        for a_, b_ in zip(P_, P_[1:]): Ls.append(Ls[-1] + (b_ - a_).length)
        s_ = Ls[-1] * max(0.0, min(1.0, frac)); k = 0
        while k < len(Ls) - 2 and Ls[k + 1] < s_: k += 1
        u = (s_ - Ls[k]) / max(1e-6, Ls[k + 1] - Ls[k]); c = P_[k].lerp(P_[k + 1], u); t_ = (P_[k + 1] - P_[k]).normalized()
        self.o.location = c; self.o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(t_); self.o.scale = (scl, scl, scl)
