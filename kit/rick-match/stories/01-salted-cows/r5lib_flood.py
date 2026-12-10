"""r5 FLOOD section kit (anim_r5_flood.py). New code only; sets/r4lib/s3lib/toonrig are imported, never edited.
- build_set: sets.build_road at noon (no herd) + the road continued south (ground, fences, ruts, grass, a farm), the
  CITY 100 MI milepost (halfway), a few props.
- gz_bvh: ground height after a cache load.
- KeyCam: camera channels (loc xyz, yaw, pitch, lens) on monotone cubics: moves ease into holds, no overshoot.
- Flood: the river rushing down the road (one heightfield mesh rebuilt per frame: a curling crest, flowing noise, foam).
- Jets: the cows letting the river go (tapered water arcs from under each raised tail).
- Spray: droplets thrown off the crest (analytic trajectories, so no boiling).
- Bills: the buyer's money exploding into a swirl and riding the water."""
import bpy, bmesh, math, random, os
from mathutils import Vector, Quaternion, Matrix, noise
from mathutils.bvhtree import BVHTree
import numpy as np
import sets as S

def rx(y): return 6.0 * math.sin(y / 140.0)
def drx(y): return 6.0 / 140.0 * math.cos(y / 140.0)
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def smoother(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)
def sm(a, b, f): return ease((f - a) / max(1e-6, b - a))
def bump(a, b, c, f): return sm(a, b, f) * (1 - sm(b, c, f))


# ================================================================ the set
def build_set(cam):
    import farm as F
    import s3lib as L3
    W = S.build_road(time="noon", herd_n=0, herd_mode="walk", cam=cam, skinny=0.0)
    gz = W["gz"]
    roots = [o for o in bpy.data.objects if o.name.startswith("signpost") and o.parent is None]
    kill = []
    for o in roots: kill += [o] + list(o.children_recursive)
    for c in kill: bpy.data.objects.remove(c, do_unlink=True)
    gm = bpy.data.materials.get("road")
    # the road continued SOUTH (the flood carries him down it): ground, fences, ruts, grass, litter
    S.ground("ground_s", (240, 300), (100, 150), S.road_gz, gm,
             {"g1": lambda x, y: 1.0 if abs(x - rx(y)) < 3.6 else 0.0, "g2": lambda x, y: max(0, 1 - abs(abs(x - rx(y)) - 0.85) / 0.4)},
             center=(0, -209.5))
    for sd in (-1, 1):
        S.fence([(rx(y) + sd * 4.6, y) for y in range(-90, -26, 4)], S.road_gz, seed=7 + (sd > 0), name="fence_s")
    gz2 = S.road_detail_ground(gm, S.road_gz, yr=(-34.0, -11.95), step=0.04, seed=77)
    gt = ("#2a3818", "#7a8a40", "#d8d090")
    def verge(r):
        y = r.uniform(-60, -10); x = rx(y) + r.choice((-1, 1)) * r.uniform(3.6, 5.4); return (x, y)
    S.grass_scatter(1500, verge, S.road_gz, gt, (0.3, 0.85), seed=91)
    def fields(r):
        y = r.uniform(-140, -10); x = rx(y) + r.choice((-1, 1)) * r.uniform(5.0, 50); return (x, y)
    S.grass_scatter(1600, fields, S.road_gz, gt, (0.3, 0.8), seed=92)
    def road(r):
        y = r.uniform(-34, -12); x = rx(y) + r.uniform(-3.2, 3.2); return (x, y)
    S.ground_litter(road, S.road_gz, n_straw=350, n_sticks=24, n_pebbles=160, seed=93)
    def at(dx, y): x = rx(y) + dx; return (x, y, S.road_gz(x, y) - 0.05)
    # busy roadside to the west (behind the buyer) and to the south (where he is swept)
    F.farmhouse(at(-19.0, -3.0), math.radians(-90), name="s_house")
    F.barn(at(-26.0, -24.0), math.radians(-80), color="#9a3a2c", name="s_barn")
    F.silo(at(-33.0, -14.0), 0.0, name="s_silo")
    F.windmill(at(21.0, -30.0), math.radians(90), spin=0.4, name="s_windmill")
    F.hay(at(-11.0, 5.0), 0.7); F.hay(at(10.5, -16.0), 1.9, layers=(2, 1)); F.hay(at(-12.0, -40.0), 0.2)
    F.barn(at(24.0, -62.0), math.radians(95), color="#8a5a3a", name="s_barn2")
    S.wagon(at(6.6, -9.0), rot_z=math.radians(80), load=0.0, name="s_wagon")
    S.trees(14, lambda r: (r.choice((-1, 1)) * r.uniform(14, 90), r.uniform(-160, -6)), S.road_gz, (7, 12), seed=95, leaf="#8aa060")
    # halfway: the milepost on the west verge, board pointing to the city (+y), text facing the road
    L3.milepost((rx(-1.9) - 4.05, -1.9), S.road_gz, "CITY  100 MI")
    S.one_shadow_check()
    return W


def gz_bvh():
    dg = bpy.context.evaluated_depsgraph_get(); V, P = [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or not (o.name.startswith("ground") or o.name.startswith("road_detail")): continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); b = len(V)
        co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world); Wp = co @ M[:3, :3].T + M[:3, 3]
        V += [Vector(p) for p in Wp]; P += [[b + i for i in p.vertices] for p in me.polygons]; oe.to_mesh_clear()
    bvh = BVHTree.FromPolygons(V, P, epsilon=0.0); cache = {}
    def gz(x, y):
        k = (round(x, 3), round(y, 3))
        if k in cache: return cache[k]
        h = bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)), 200.0)
        z = h[0].z if h[0] is not None else S.road_gz(x, y); cache[k] = z; return z
    return gz


# ================================================================ camera
def mono_cubic(keys, f):
    if f <= keys[0][0]: return keys[0][1]
    if f >= keys[-1][0]: return keys[-1][1]
    xs = [k[0] for k in keys]; ys = [k[1] for k in keys]; n = len(keys)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, n - 1)] + [d[-1]]
    m[0] = 0.0; m[-1] = 0.0
    for i in range(n - 1):
        if d[i] == 0: m[i] = m[i + 1] = 0.0; continue
        a, b = m[i] / d[i], m[i + 1] / d[i]; s = a * a + b * b
        if s > 9: t = 3 / math.sqrt(s); m[i] = t * a * d[i]; m[i + 1] = t * b * d[i]
    i = max(j for j in range(n - 1) if xs[j] <= f)
    h = xs[i + 1] - xs[i]; t = (f - xs[i]) / h
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]


class KeyCam:
    """keys: (f, loc, aim, lens). Position per axis, yaw/pitch of the aim direction (unwrapped) and the lens each run on a
    monotone cubic: it eases into every key that is a turning point and flows through the rest."""
    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0]); ch = {k: [] for k in ("x", "y", "z", "yaw", "pit", "lens")}; prev = None
        for f, l, a, n in self.keys:
            d = Vector(a) - Vector(l); yaw = math.degrees(math.atan2(d.y, d.x)); pit = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
            if prev is not None:
                while yaw - prev > 180: yaw -= 360
                while yaw - prev < -180: yaw += 360
            prev = yaw
            for k_, v in zip(("x", "y", "z", "yaw", "pit", "lens"), (l[0], l[1], l[2], yaw, pit, n)): ch[k_].append((float(f), float(v)))
        self.ch = ch
    def at(self, f):
        v = {k: mono_cubic(c, f) for k, c in self.ch.items()}
        L = Vector((v["x"], v["y"], v["z"])); yw, pt = math.radians(v["yaw"]), math.radians(v["pit"])
        D = Vector((math.cos(pt) * math.cos(yw), math.cos(pt) * math.sin(yw), math.sin(pt)))
        return L, L + D * 10.0, v["lens"]
    def set(self, cam, f):
        l, a, n = self.at(f); cam.location = l; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (a - l).to_track_quat("-Z", "Y"); cam.data.lens = n


# ================================================================ materials
WATER_COLS = None   # r6 v11: (body, deep, foam) hex override
def water_mat(name="flood_water"):
    """cartoon river water: saturated blue, glossy, foam where the per-vertex 'foam' attribute says (crest, front) and in
    streaks that flow with the water (the mapping's offset is moved every frame: node 'flow')"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.07; b.inputs["IOR"].default_value = 1.33
    try: b.inputs["Specular IOR Level"].default_value = 0.22   # keep the blue: full fresnel turned it sky-white at grazing angles
    except Exception: pass
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.name = "flow"; mp.inputs["Scale"].default_value = (1.6, 0.5, 1.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 6; nz.inputs["Roughness"].default_value = 0.55
    L(mp.outputs[0], nz.inputs["Vector"])
    st = N.new("ShaderNodeMapRange"); st.inputs["From Min"].default_value = 0.62; st.inputs["From Max"].default_value = 0.69; L(nz.outputs["Fac"], st.inputs["Value"])
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "foam"
    st2 = N.new("ShaderNodeMath"); st2.operation = "MULTIPLY"; st2.inputs[1].default_value = 0.75; L(st.outputs["Result"], st2.inputs[0])
    mx_ = N.new("ShaderNodeMath"); mx_.operation = "MAXIMUM"; L(st2.outputs[0], mx_.inputs[0]); L(at.outputs["Fac"], mx_.inputs[1])
    cl = N.new("ShaderNodeMath"); cl.operation = "MINIMUM"; cl.inputs[1].default_value = 1.0; L(mx_.outputs[0], cl.inputs[0])
    depth = N.new("ShaderNodeAttribute"); depth.attribute_name = "deep"
    c1 = N.new("ShaderNodeMix"); c1.data_type = "RGBA"; L(depth.outputs["Fac"], c1.inputs["Factor"])
    _wc = WATER_COLS or ("#1677c9", "#0b3d8c", "#f6fbff")   # r6 v11: WATER_COLS = the r5 look ("#1f9ad6", "#0a4c9a", "#f4fbff")
    c1.inputs[6].default_value = S.lin(_wc[0]); c1.inputs[7].default_value = S.lin(_wc[1])   # r6 v8: rich blue
    c2 = N.new("ShaderNodeMix"); c2.data_type = "RGBA"; L(cl.outputs[0], c2.inputs["Factor"]); L(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = S.lin(_wc[2])   # r6 v8: white foam on rich blue
    # r6 v9: a breaker - navy at the base -> bright blue up the body -> a thick white crest; opaque at grazing angles
    hg = N.new("ShaderNodeAttribute"); hg.attribute_name = "hgt"; v9 = N.new("ShaderNodeAttribute"); v9.attribute_name = "v9"
    rp = N.new("ShaderNodeValToRGB"); el = rp.color_ramp.elements
    el[0].position = 0.0; el[0].color = S.lin("#06214d"); el[1].position = 0.9; el[1].color = S.lin("#2a92e6")
    e_ = el.new(0.45); e_.color = S.lin("#0c55ad")
    L(hg.outputs["Fac"], rp.inputs["Fac"])
    c3 = N.new("ShaderNodeMix"); c3.data_type = "RGBA"; L(cl.outputs[0], c3.inputs["Factor"]); L(rp.outputs["Color"], c3.inputs[6]); c3.inputs[7].default_value = S.lin("#f8fcff")
    c4 = N.new("ShaderNodeMix"); c4.data_type = "RGBA"; L(v9.outputs["Fac"], c4.inputs["Factor"]); L(c2.outputs[2], c4.inputs[6]); L(c3.outputs[2], c4.inputs[7])
    L(c4.outputs[2], b.inputs["Base Color"])
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.55
    gr = N.new("ShaderNodeMapRange"); gr.inputs["From Min"].default_value = 0.35; gr.inputs["From Max"].default_value = 0.8; L(lw.outputs["Facing"], gr.inputs["Value"])
    gm = N.new("ShaderNodeMath"); gm.operation = "MULTIPLY"; L(gr.outputs["Result"], gm.inputs[0]); L(v9.outputs["Fac"], gm.inputs[1])
    df = N.new("ShaderNodeBsdfDiffuse"); L(c4.outputs[2], df.inputs["Color"])
    ms = N.new("ShaderNodeMixShader"); out = N["Material Output"]
    L(gm.outputs[0], ms.inputs[0]); L(b.outputs[0], ms.inputs[1]); L(df.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs["Surface"])
    rg = N.new("ShaderNodeMapRange"); rg.inputs["To Min"].default_value = 0.07; rg.inputs["To Max"].default_value = 0.45; L(cl.outputs[0], rg.inputs["Value"]); L(rg.outputs["Result"], b.inputs["Roughness"])
    _v9 = [n_ for n_ in N if n_.type == "ATTRIBUTE" and n_.attribute_name == "v9"][0]
    # r6 v10: TOON / painted water (no gloss, no sky reflections): stepped saturated bands by height, foam lines along the
    # flow, a thick white scalloped crest cap with bubbles; diffuse + emission like the painted cows
    _hg = [n_ for n_ in N if n_.type == "ATTRIBUTE" and n_.attribute_name == "hgt"][0]
    nj = N.new("ShaderNodeTexNoise"); nj.inputs["Scale"].default_value = 7.0; nj.inputs["Detail"].default_value = 2; L(mp.outputs[0], nj.inputs["Vector"])
    hj = N.new("ShaderNodeMath"); hj.operation = "MULTIPLY_ADD"; L(nj.outputs["Fac"], hj.inputs[0]); hj.inputs[1].default_value = 0.1; L(_hg.outputs["Fac"], hj.inputs[2])
    r9 = N.new("ShaderNodeValToRGB"); r9.color_ramp.interpolation = "CONSTANT"; e9 = r9.color_ramp.elements
    e9[0].position = 0.0; e9[0].color = S.lin("#061c50"); e9[1].position = 0.86; e9[1].color = S.lin("#33a6ec")
    for pos_, col_ in ((0.3, "#0a3f9c"), (0.55, "#1263c8"), (0.74, "#1d84dc"), (0.95, "#86dcf8")):
        e_ = e9.new(pos_); e_.color = S.lin(col_)
    L(hj.outputs[0], r9.inputs["Fac"])
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 1.1
    wv.inputs["Distortion"].default_value = 9.0; wv.inputs["Detail"].default_value = 3.0; L(mp.outputs[0], wv.inputs["Vector"])
    ln = N.new("ShaderNodeMapRange"); ln.inputs["From Min"].default_value = 0.94; ln.inputs["From Max"].default_value = 0.975; L(wv.outputs["Fac"], ln.inputs["Value"])
    lnk = N.new("ShaderNodeMath"); lnk.operation = "MULTIPLY"; lnk.inputs[1].default_value = 0.65; L(ln.outputs["Result"], lnk.inputs[0])
    nc = N.new("ShaderNodeTexNoise"); nc.inputs["Scale"].default_value = 3.5; nc.inputs["Detail"].default_value = 3; L(mp.outputs[0], nc.inputs["Vector"])
    _fo = [n_ for n_ in N if n_.type == "ATTRIBUTE" and n_.attribute_name == "foam"][0]
    cj = N.new("ShaderNodeMath"); cj.operation = "MULTIPLY_ADD"; L(nc.outputs["Fac"], cj.inputs[0]); cj.inputs[1].default_value = 0.45; L(_fo.outputs["Fac"], cj.inputs[2])
    cap = N.new("ShaderNodeMapRange"); cap.inputs["From Min"].default_value = 0.66; cap.inputs["From Max"].default_value = 0.72; L(cj.outputs[0], cap.inputs["Value"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 16.0; L(mp.outputs[0], vo.inputs["Vector"])
    bub = N.new("ShaderNodeMapRange"); bub.inputs["From Min"].default_value = 0.2; bub.inputs["From Max"].default_value = 0.14; L(vo.outputs["Distance"], bub.inputs["Value"])
    bm_ = N.new("ShaderNodeMapRange"); bm_.inputs["From Min"].default_value = 0.2; bm_.inputs["From Max"].default_value = 0.42; L(_fo.outputs["Fac"], bm_.inputs["Value"])
    bb = N.new("ShaderNodeMath"); bb.operation = "MULTIPLY"; L(bub.outputs["Result"], bb.inputs[0]); L(bm_.outputs["Result"], bb.inputs[1])
    w1 = N.new("ShaderNodeMath"); w1.operation = "MAXIMUM"; L(cap.outputs["Result"], w1.inputs[0]); L(bb.outputs[0], w1.inputs[1])
    w2 = N.new("ShaderNodeMath"); w2.operation = "MAXIMUM"; L(w1.outputs[0], w2.inputs[0]); L(lnk.outputs[0], w2.inputs[1])
    c9 = N.new("ShaderNodeMix"); c9.data_type = "RGBA"; L(w2.outputs[0], c9.inputs["Factor"]); L(r9.outputs["Color"], c9.inputs[6]); c9.inputs[7].default_value = S.lin("#ffffff")
    d9 = N.new("ShaderNodeBsdfDiffuse"); L(c9.outputs[2], d9.inputs["Color"])
    em9 = N.new("ShaderNodeEmission"); L(c9.outputs[2], em9.inputs["Color"]); em9.inputs["Strength"].default_value = 0.45
    ad9 = N.new("ShaderNodeAddShader"); L(d9.outputs[0], ad9.inputs[0]); L(em9.outputs[0], ad9.inputs[1])
    _out = N["Material Output"]; _old = _out.inputs["Surface"].links[0].from_node
    mx9 = N.new("ShaderNodeMixShader"); L(_v9.outputs["Fac"], mx9.inputs[0]); L(_old.outputs[0], mx9.inputs[1]); L(ad9.outputs[0], mx9.inputs[2]); L(mx9.outputs[0], _out.inputs["Surface"])
    rv = N.new("ShaderNodeMath"); rv.operation = "MULTIPLY"; rv.inputs[1].default_value = 0.32; L(_v9.outputs["Fac"], rv.inputs[0])
    rmx = N.new("ShaderNodeMath"); rmx.operation = "MAXIMUM"; L(rg.outputs["Result"], rmx.inputs[0]); L(rv.outputs[0], rmx.inputs[1]); L(rmx.outputs[0], b.inputs["Roughness"])   # v9: no mirror
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 5.0; nz2.inputs["Detail"].default_value = 4; L(mp.outputs[0], nz2.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.04; L(nz2.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    try:
        b.inputs["Emission Color"].default_value = S.lin("#bfe8ff"); b.inputs["Emission Strength"].default_value = 0.0
        em = N.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 0.15; L(cl.outputs[0], em.inputs[0]); L(em.outputs[0], b.inputs["Emission Strength"])
    except Exception: pass
    return m


def flow_offset(m, f, speed=0.22):
    nd = m.node_tree.nodes.get("flow")
    if nd: nd.inputs["Location"].default_value = (0.0, speed * f * 0.5, 0.013 * f)


def drop_mat():
    m = bpy.data.materials.get("flood_drop")
    if m: return m
    m = bpy.data.materials.new("flood_drop"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = S.lin("#e8f6ff"); b.inputs["Roughness"].default_value = 0.15
    try: b.inputs["Emission Color"].default_value = S.lin("#ffffff"); b.inputs["Emission Strength"].default_value = 0.35
    except Exception: pass
    return m


def _set_mesh(o, verts, faces, attrs=None):
    me = o.data; me.clear_geometry()
    V = np.asarray(verts, np.float32).reshape(-1, 3); Fc = np.asarray(faces, np.int32)
    if len(V) == 0: return
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    if len(Fc):
        nv = Fc.shape[1]; me.loops.add(Fc.size); me.loops.foreach_set("vertex_index", Fc.ravel())
        me.polygons.add(len(Fc)); me.polygons.foreach_set("loop_start", np.arange(0, Fc.size, nv, dtype=np.int32))
    me.update()
    for p in me.polygons: p.use_smooth = True
    for k, arr in (attrs or {}).items():
        a = me.attributes.get(k) or me.attributes.new(k, "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(arr, np.float32))


def new_obj(name, mat):
    me = bpy.data.meshes.new(name); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


# ================================================================ the flood
class Flood:
    """the drunk river let go: a heightfield over the road (fence to fence) from the front yf(f) back to y=Y1.
    sgn=+1: the water lies at y > yf and runs toward -y (r5/r6); sgn=-1: it lies at y < yf and runs toward +y (r6 v8).
    depth(f) rises as the cows let go; the front is a rolling crest (h_c) with a curling lip. r6 v8: a TALL crest (Hc > 1)
    widens, moves back from the face and its lip leans far forward (lip_k) - the wave rears up and curls over."""
    def __init__(self, gz, yf_fn, depth_fn, crest_fn, Y1=112.0, half=4.45, sgn=1):
        self.gz, self.yf, self.depth, self.crest = gz, yf_fn, depth_fn, crest_fn; self.Y1 = Y1; self.half = half; self.sgn = sgn
        self.mat = water_mat(); self.o = new_obj("flood", self.mat); self.nx = 44; self.foam_k = 1.0; self.foam_w = 1.0; self.lip_k = 0.45; self.v9 = lambda f: 0.0; self.lip_fn = None; self.foam_fn = None
        self.o.visible_shadow = True
    def surf(self, x, y, f):
        """water surface z at (x, y) (no lip), or None where it is dry"""
        yf = self.yf(f)
        if yf is None: return None
        yl = self.yfl(x, f, yf)
        if (y - yl) * self.sgn < 0: return None
        u = (x - rx(y)) / self.half
        if abs(u) > 1.0: return None
        return self._h(x, y, u, f, yl)[0]
    def yfl(self, x, f, yf):
        """v2: the front is not a ruler line - it bulges and lags across the road (a lobed, rolling front)"""
        return yf + 0.3 * math.sin(x * 1.15 + f * 0.13) + 0.2 * noise.noise(Vector((x * 0.8, f * 0.05, 7.0)))
    def shape(self, Hc):
        g = max(0.0, Hc - 1.0); return 0.75 + 0.45 * g, 0.85 + 0.4 * g, 0.55 + 0.35 * g   # crest centre, crest width, face width
    def _h(self, x, y, u, f, yf):
        s = (y - yf) * self.sgn; D = self.depth(f); Hc = self.crest(f); s0, wc, fw = self.shape(Hc)
        w9 = self.v9(f)
        edge = max(0.0, 1.0 - abs(u) ** (6 + 26 * w9))   # v9: a near-vertical end wall at the fences (opaque, not a pale ramp)
        face = sm(0.0, fw, s)                                       # the steep front face
        crest = Hc * math.exp(-((s - s0) / wc) ** 2) * (0.75 + 0.25 * noise.noise(Vector((x * 0.6, f * 0.07, 3.0))))
        tail = Hc * 0.25 * math.exp(-((s - 2.6 - 1.5 * max(0.0, Hc - 1)) / 1.6) ** 2)
        fl = y + self.sgn * 0.24 * f
        n = 0.11 * noise.noise(Vector((x * 0.9, fl * 0.55, f * 0.05))) + 0.05 * noise.noise(Vector((x * 2.6, fl * 1.7, f * 0.11 + 5)))
        h = (D * face + crest * face + tail) * edge + n * edge * min(1.0, D / 0.2)
        h *= sm(0.0, 3.0, (self.Y1 - y) * self.sgn)   # the far end tapers into the road (no ledge)
        q = s0 / 0.75
        foam = min(1.0, max(0.0, 1.2 * self.foam_k * math.exp(-((s - 0.83 * s0) / (0.26 * q * self.foam_w)) ** 2) * min(1.0, Hc / 0.5) + 0.3 * (1 - edge)))   # v11: foam_w narrows the band on a tall crest
        if w9 > 0:   # v9: a thick white crest over the top of the breaker, churn foam behind the face, a foam band at the sides
            top = (crest * face) / max(0.5, Hc)
            f9 = max(sm(0.66, 0.82, top) * min(1.0, Hc / 1.5), (self.foam_fn(x, y, f) if self.foam_fn else 0.0), 0.6 * sm(0.975, 0.995, abs(u)),
                     0.3 * max(0.0, noise.noise(Vector((x * 1.3, s * 0.9, f * 0.15 + 2)))) * math.exp(-((s - s0 - wc) / (0.6 * wc)) ** 2))
            fo_old = min(1.0, max(0.0, 1.2 * self.foam_k * math.exp(-((s - 0.83 * s0) / (0.26 * q)) ** 2) * min(1.0, Hc / 0.5)))
            foam = foam + (min(1.0, max(f9, 0.5 * fo_old)) - foam) * w9
        return self.gz(x, y) + 0.02 + max(0.0, h) - 0.02 * (1 - face), foam, crest * face
    def update(self, f):
        yf = self.yf(f)
        if yf is None or self.depth(f) < 0.005:
            self.o.hide_render = True; return
        self.o.hide_render = False; sg = self.sgn
        S_end = (self.Y1 - yf) * sg
        ss = [-0.5 + 0.12 * k for k in range(4)]; s_ = 0.0
        while s_ < S_end:
            ss.append(s_); s_ += 0.12 if s_ < 3.0 + 2.0 * max(0.0, self.crest(f) - 1) else (0.3 if s_ < 12 else (0.6 if s_ < 35 else 2.0))
        ss.append(S_end)
        rows = [yf + sg * v for v in ss]
        s0, wc, fw = self.shape(self.crest(f)); q = s0 / 0.75
        V = []; foam = []; deep = []; hgt = []; nx = self.nx
        for y in rows:
            for i in range(nx + 1):
                u = -1 + 2 * i / nx; x = rx(y) + u * self.half
                yl = self.yfl(x, f, yf); s = (y - yl) * sg
                z, fo, cr = self._h(x, y, u, f, yl)
                lean = self.lip_k * cr * sm(0.3 * q, 1.0 * q, s) * (1 - sm(1.0 * q, 1.8 * q, s)) if s < 1.8 * q else 0.0   # the lip leans forward over the face
                yy = y - sg * lean
                if s < 0.02: z = self.gz(x, y) + (0.005 if s >= 0 else -0.06)   # ahead of the lobed front: tucked under the road
                if self.lip_fn is not None:   # v9: the top of a tall crest curls far forward over the face
                    yy -= sg * self.lip_fn(f, cr, s, q, z - self.gz(x, y))
                V.append((x, yy, z)); foam.append(fo); deep.append(min(1.0, max(0.0, (z - self.gz(x, y)) / 0.7)))
                hgt.append(min(1.0, max(0.0, (z - self.gz(x, y)) / max(1.0, 0.92 * (self.crest(f) + self.depth(f))))))
        Fc = []
        for j in range(len(rows) - 1):
            for i in range(nx):
                a = j * (nx + 1) + i; Fc.append((a, a + 1, a + nx + 2, a + nx + 1) if sg > 0 else (a, a + nx + 1, a + nx + 2, a + 1))
        _set_mesh(self.o, V, Fc, {"foam": foam, "deep": deep, "hgt": hgt, "v9": [self.v9(f)] * len(V)})
        flow_offset(self.mat, f, 0.22 * sg)


# ================================================================ the jets (cows letting the river go)
JET_V0, JET_UP = 2.1, 0.35
JET_R = (0.024, 0.026)
class Jets:
    def __init__(self, mat):
        self.o = new_obj("jets", mat); self.o.visible_shadow = False; self.mat = mat
    def update(self, f, sources):
        """sources: [(start, dir(unit, horizontal back), power 0..1, seed)]"""
        V = []; Fc = []; foam = []; deep = []; ring = 8
        for (P0, dirv, pw, sd) in sources:
            if pw <= 0.01: continue
            v0 = JET_V0 * (0.55 + 0.45 * pw); g = 9.8   # r6: shorter, droopier gush - it pours down behind the cow instead of a tube at the lens
            Vv = dirv * v0 + Vector((0, 0, JET_UP * v0))
            T = (Vv.z + math.sqrt(Vv.z ** 2 + 2 * g * max(0.05, P0.z - 0.1))) / g
            T *= min(1.0, pw * 3.0)   # the burst: the arc grows out over the first frames
            n = 14; base = len(V); r0 = JET_R[0] + JET_R[1] * pw   # r6 v11: JET_R knob (thick, readable jets)
            pts = []
            for k in range(n + 1):
                t = T * k / n; w = 0.03 * math.sin(f * 1.3 + sd + k * 0.7) * (k / n)
                p = P0 + Vv * t + Vector((0, 0, -0.5 * g * t * t)) + Vector((w, -w, 0.5 * w))
                pts.append(p)
            for k, p in enumerate(pts):
                tg = (pts[min(n, k + 1)] - pts[max(0, k - 1)]).normalized(); a1 = tg.cross(Vector((0, 0, 1))).normalized(); a2 = a1.cross(tg).normalized()
                r = r0 * (0.8 + 1.1 * (k / n) ** 2) * (1 + 0.15 * math.sin(f * 2.1 + k + sd))
                for j in range(ring):
                    an = 2 * math.pi * j / ring; V.append(tuple(p + (a1 * math.cos(an) + a2 * math.sin(an)) * r)); foam.append(min(1.0, 0.22 + 0.5 * max(0.0, math.sin(k * 1.35 - f * 1.15 + sd * 3.1)) ** 2 + 0.5 * (k / n) ** 3)); deep.append(0.15 + 0.3 * (j % 2))
            for k in range(n):
                for j in range(ring):
                    a = base + k * ring + j; b = base + k * ring + (j + 1) % ring; Fc.append((a, b, b + ring, a + ring))
        _set_mesh(self.o, V, Fc, {"foam": foam, "deep": deep}); self.o.hide_render = not V; flow_offset(self.mat, f)


# ================================================================ spray droplets
class Spray:
    """emitters: fn(f) -> [(pos, base velocity, rate per frame, spread)]. Droplets live `life` frames on real ballistic paths;
    the set of droplets is a pure function of the frame (seeded per spawn), so frames never boil."""
    def __init__(self, emit_fn, life=14, name="spray"):
        self.o = new_obj(name, drop_mat()); self.o.visible_shadow = False; self.emit = emit_fn; self.life = life; self.rk = 1.0
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); self.ico = [tuple(v.co) for v in bm.verts]
        self.icof = [tuple(v.index for v in fc.verts) for fc in bm.faces]; bm.free()
    def update(self, f):
        V = []; Fc = []
        for f0 in range(int(f) - self.life, int(f) + 1):
            for ei, (P, Vb, rate, spread) in enumerate(self.emit(f0)):
                rng = random.Random(f0 * 7919 + ei * 131)
                for k in range(int(rate)):
                    t = f - f0 + rng.uniform(0, 1)
                    if t < 0 or t > self.life: continue
                    v = Vb + Vector((rng.gauss(0, spread), rng.gauss(0, spread), abs(rng.gauss(0, spread)) * 1.3))
                    p = P + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.15, 0.15), 0)) + v * (t / 24.0) + Vector((0, 0, -4.9 * (t / 24.0) ** 2))
                    if p.z < P.z - 0.3: continue
                    r = self.rk * rng.uniform(0.012, 0.035) * (1.0 - 0.5 * t / self.life); b = len(V)
                    V += [(p.x + c[0] * r, p.y + c[1] * r, p.z + c[2] * r) for c in self.ico]; Fc += [tuple(b + i for i in fc) for fc in self.icof]
        _set_mesh(self.o, V, Fc); self.o.hide_render = not V


# ================================================================ the money
def bill_mesh(name, mat):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=6, y_segments=2, size=0.5)
    uvl = bm.loops.layers.uv.new()
    for v in bm.verts: v.co = Vector((v.co.x * 0.31, v.co.y * 0.13, 0.0))
    for fc in bm.faces:
        for l in fc.loops: l[uvl].uv = (l.vert.co.x / 0.31 + 0.5, l.vert.co.y / 0.13 + 0.5)
    bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.rotation_mode = "XYZ"
    o["rest"] = [tuple(v.co) for v in me.vertices]
    return o


def bend_bill(o, k):
    me = o.data; rest = o["rest"]
    for v, r in zip(me.vertices, rest): v.co = Vector((r[0], r[1], k * (r[0] / 0.155) ** 2 * 0.05))


# ================================================================ r6: faces with the scream-O mouth (r5lib_flood_faces.py)
FACE_V = "rk4_r6flood"   # own cache version: these faces are painted by r5lib_flood_faces.py (scream = dark O, no teeth)
def paint_faces_r6(toons, frames, python="python"):
    """toonrig.paint_faces, but painted by r5lib_flood_faces.py (rig/toonparts.py + the scream-O mouth)"""
    import json, hashlib, subprocess, toonrig as TR
    jobs = []; out = {}
    for t in toons:
        for f in frames:
            fp = t.face_fp(f); q = {k: (round(v / 0.02) * 0.02 if isinstance(v, float) else v) for k, v in sorted(fp.items())}
            q["_v"] = FACE_V
            key = hashlib.md5(json.dumps(q, sort_keys=True).encode()).hexdigest()[:14]
            jobs.append(dict(role=t.role, key=key, fp=q, R=t.R)); out[(t.name, f)] = os.path.join(TR.HERE, "faces", t.role, key + ".png")
    jp = os.path.join(TR.HERE, "faces", "_jobs_r6fl_%d.json" % os.getpid()); json.dump(jobs, open(jp, "w"))
    subprocess.run([python, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "r5lib_flood_faces.py"), "faces", jp, "-j", "10"], check=True)
    return out


def jet_mat():
    """r6: the jets in their own rougher, foamier water (the glossy flood material made them read as glass tubes at the lens)"""
    m = water_mat("jet_water"); b = m.node_tree.nodes["Principled BSDF"]
    for n in m.node_tree.nodes:
        if n.type == "MAP_RANGE" and abs(n.inputs["To Min"].default_value - 0.07) < 1e-4:
            n.inputs["To Min"].default_value = 0.38; n.inputs["To Max"].default_value = 0.7
    try: b.inputs["Specular IOR Level"].default_value = 0.08
    except Exception: pass
    return m
