"""S3 helpers (DIRECTION_S3_V1.md): the night road, the milepost, rib relief, walking-cow bake with phase offsets,
the vulture, the lantern card, soft cards (breath, cloud wisps), ground height by raycast.
Nothing here edits a shared module: sets.py / r4lib.py / r4crowd.py are only CALLED (copied pieces are marked)."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
import sets as S
import toon_cow as TC
import farm as F
import r4lib as R4

VH = 0.0354   # herd speed, metres a frame (0.85 m/s)


def rx(y): return 6.0 * math.sin(y / 140.0)


def drx(y): return 6.0 / 140.0 * math.cos(y / 140.0)


def dvec(az, el):
    return Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))


def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


# ================================================================ the set: build_road (day) -> night branch
MOON_AZ, MOON_EL, MOON_E, FILL_K = 40.0, 30.0, 4.2, 0.42


def night_road(cam):
    """sets.build_road as built for S7, then relit for night (sheet s4): moon key az 40 / el 30 #b8ccff 4.2, soft fill
    az 220 at 0.42 of it, the night HDRI + stars + moon disc (behind the camera), bluish haze, a lamplit farmhouse and a
    turning windmill on the far (west) side where the camera looks. Returns dict(key=<card light empty>, moon=, fill=)."""
    W = S.build_road(time="noon", herd_n=0, herd_mode="walk", cam=cam, skinny=1.0)
    for nm in ("sun", "bounce_fill", "haze", "motes", "fire_key", "signpost"):
        for o in [o for o in bpy.data.objects if o.name == nm or o.name.startswith(nm + ".")]:
            for c in [o] + list(o.children_recursive): bpy.data.objects.remove(c, do_unlink=True)
    for o in [o for o in bpy.data.objects if o.name.startswith("signpost") or (o.type == "FONT" and "3 MI" in getattr(o.data, "body", ""))]:
        bpy.data.objects.remove(o, do_unlink=True)
    # the S7 sign's text mesh (text_mesh -> a converted mesh) is parented to the signpost root and went with it
    # t1 test: (1.7, 0.75) / #a8b8ff read as a pale DAY sky with white clouds (the refs are deep saturated blue). The sky's
    # glow stays with the moon at az 40 (behind the camera); the camera side gets a deeper blue tint and a painted gradient
    # darker overhead, so the stars read.
    S.sky("kloppenheim_07_puresky_4k.hdr", 1.0, sky_only=(0.95, 0.7), tint="#7088ff", sat=1.4, sun_az=MOON_AZ, grad=("#c0c8ff", "#9098e0", "#3a46a0"))
    moon = S.sun(MOON_AZ, MOON_EL, MOON_E, "#b8ccff", angle=0.5, name="moon")
    key = S.key_from_sun(moon, 60.0, (0, 12, 1)); key.name = "moon_key"
    S.moon_disc(MOON_AZ, MOON_EL, center=(0, 12, 1.5)); S.star_dome(center=(0, 12, 0.0))
    fill = S.sun(MOON_AZ + 180.0, 22.0, MOON_E * FILL_K, "#8a9ad8", angle=60.0, name="sky_fill")
    S.haze((0, 120, 14), (420, 520, 28), 0.0007, "#8fa4dc", 0.4, name="night_haze")
    bpy.context.scene.view_settings.exposure = 0.95
    def at(dx, y): x = rx(y) + dx; return (x, y, W["gz"](x, y) - 0.05)
    F.farmhouse(at(-30.0, 3.0), math.radians(-90), name="w_house", night=True)
    F.windmill(at(-26.0, 17.5), math.radians(90), spin=0.4, name="w_windmill")
    night_tint()
    S.one_shadow_check()
    return dict(key=key, moon=moon, fill=fill, gz=W["gz"])


NIGHT_SKIP = ("star", "moon", "window", "glow", "haze", "mist", "sky", "lamp", "lantern", "fire", "emit", "flame")


def night_tint(col="#a2b2e8"):
    """t2 test: the road set is painted for noon - under the moon the beige road read as day. Every set material's
    albedo is multiplied by a moonlit blue (the refs' whole set goes blue at night); lamps, windows and the sky are skipped.
    Runs before any cow or person exists, so only the set is tinted."""
    tint = S.lin(col); n = 0
    for m in bpy.data.materials:
        if not m.use_nodes or any(k in m.name.lower() for k in NIGHT_SKIP): continue
        nt = m.node_tree
        for b in [x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"]:
            inp = b.inputs["Base Color"]
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
            A = [x for x in mx.inputs if x.identifier == "A_Color"][0]; B = [x for x in mx.inputs if x.identifier == "B_Color"][0]
            B.default_value = tuple(tint[:3]) + (1.0,)
            if inp.is_linked: nt.links.new(inp.links[0].from_socket, A)
            else: A.default_value = tuple(inp.default_value)
            nt.links.new(mx.outputs["Result"], inp); n += 1
    print("night tint on", n, "BSDFs", flush=True)
    return n


def ground_bvh():
    """the ground height after a cache load (build_road's gz closure is not in the .blend): raycast the ground + the
    displaced road strip"""
    dg = bpy.context.evaluated_depsgraph_get(); V, P = [], []
    for nm in ("ground", "road_detail"):
        o = bpy.data.objects.get(nm)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; b = len(V)
        co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        M = np.array(mw); W_ = co @ M[:3, :3].T + M[:3, 3]
        V += [Vector(p) for p in W_]; P += [[b + i for i in p.vertices] for p in me.polygons]; oe.to_mesh_clear()
    bvh = BVHTree.FromPolygons(V, P, epsilon=0.0)
    cache = {}
    def gz(x, y):
        k = (round(x, 3), round(y, 3))
        if k in cache: return cache[k]
        hit = bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)), 200.0)
        z = hit[0].z if hit[0] is not None else 0.0
        cache[k] = z; return z
    return gz


# ================================================================ milepost (sets.signpost copy: wider board + arrow)
def milepost(loc, gz, txt="CITY  200 MI", rot_z=math.radians(90.0), board_w=1.9):
    """a leaning roadside post with one board pointing along local +x (rot_z 90: points +y, text faces +x / the camera),
    an arrow-tipped end, weathered plank paint, ink outline"""
    import props_lib as P
    x, y = loc; root = P._root("milepost", (x, y, gz(x, y)), rot_z); mb = P.MB()
    P.box(mb, (0, 0, 1.2), (0.13, 0.13, 2.4), bevel=0.012, grain=2, mi=0, mi_end=1)
    x0 = -0.22; x1 = x0 + board_w
    P.box(mb, ((x0 + x1) / 2 - 0.12, -0.08, 2.05), (board_w - 0.24, 0.05, 0.36), bevel=0.01, grain=0, mi=0, mi_end=1)
    mb.build("milepost_wood", [S.M_plank("#9a7a58", "milepost_wood"), P.endgrain_mat("milepost_end")], root, sharp=40)
    # the arrow tip: a triangular prism on the board's +x end
    bm = bmesh.new(); xa = x1 - 0.24; h = 0.25
    vs = [bm.verts.new((xa, yy, 2.05 + dz)) for yy in (-0.105, -0.055) for dz in (h, -h)] + [bm.verts.new((x1 + 0.02, yy, 2.05)) for yy in (-0.105, -0.055)]
    for f_ in ((0, 1, 5, 4), (2, 3, 5, 4), (0, 2, 4), (1, 3, 5), (0, 1, 3, 2)):
        try: bm.faces.new([vs[i] for i in f_])
        except Exception: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("milepost_arrow"); bm.to_mesh(me); bm.free(); me.materials.append(S.M_plank("#9a7a58", "milepost_wood"))
    ao = bpy.data.objects.new("milepost_arrow", me); bpy.context.scene.collection.objects.link(ao); ao.parent = root
    root.rotation_euler.y = 0.05
    t = S.text_mesh(txt, 0.2, ((x0 + x1) / 2 - 0.15, -0.112, 2.05), (math.pi / 2, 0, 0), col="#2a1c14"); t.parent = root; t.name = "milepost_text"
    for o in [o for o in root.children if o.type == "MESH" and o.name != "milepost_text"]:
        try: TC.add_ink(o, 0.008)
        except Exception: pass
    return root


# ================================================================ cows
def cow_body(arm):
    return next(o for o in bpy.data.objects if o.type == "MESH" and not o.name.endswith("_ink") and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers))


def solid_flank(arm, side_sign=1.0):
    """Z: the camera-side flank (its right, side_sign +1) over the ribs, belly to spine and shoulder to hip, solid base
    colour (no white patch) - sheet: at least 0.5 x 0.7 m of black there. Edits the coat attribute (patch = R)."""
    body = cow_body(arm); me = body.data; ca = me.color_attributes.get("coat")
    if ca is None: return 0
    mw = body.matrix_world; B = arm.data.bones; amw = arm.matrix_world
    hd = amw @ B["Head"].tail_local; tl = amw @ B["Tail1"].head_local
    Fw = Vector((hd.x - tl.x, hd.y - tl.y, 0)).normalized(); Rt = Fw.cross(Vector((0, 0, 1))).normalized() * side_sign
    mid = (hd + tl) / 2; L = (hd - tl).length; n = 0
    for i, v in enumerate(me.vertices):
        p = mw @ v.co; u = (p - mid).dot(Fw) / L
        if (p - mid).dot(Rt) > 0.02 and -0.42 < u < 0.32:
            c = list(ca.data[i].color); c[0] = 0.0; ca.data[i].color = c; n += 1
    return n


def rib_relief(arm, k=1.0):
    """sheet s2 / build 4 (user: ribs must read on a black coat; painted ovals vanish): the coat's rib bump gets real
    height (distance 0.025 -> 0.06, strength 1), every rib top gets a soft moonlit highlight line and a glossier skin
    (lower roughness, more specular), so a raking moon draws each ridge; the dark grooves stay."""
    body = cow_body(arm); cm = next((m for m in body.data.materials if m and m.name.startswith("coat_")), None)
    if cm is None: return False
    nt = cm.node_tree; N = nt.nodes; L = nt.links.new
    bp = next((n for n in N if n.type == "BUMP"), None); sn = next((n for n in N if n.type == "MATH" and n.operation == "SINE"), None)
    za = next((n for n in N if n.type == "ATTRIBUTE" and n.attribute_name == "ribzone"), None)
    if not (bp and sn and za): return False
    mask = za.outputs["Fac"].links[0].to_node.outputs[0]
    bp.inputs["Strength"].default_value = 1.0 * k; bp.inputs["Distance"].default_value = 0.06 * k
    b = N["Principled BSDF"]
    ridge = N.new("ShaderNodeMapRange"); ridge.interpolation_type = "SMOOTHSTEP"; ridge.clamp = True
    ridge.inputs["From Min"].default_value = 0.35; ridge.inputs["From Max"].default_value = 0.95; L(sn.outputs[0], ridge.inputs["Value"])
    rm = N.new("ShaderNodeMath"); rm.operation = "MULTIPLY"; L(ridge.outputs["Result"], rm.inputs[0]); L(mask, rm.inputs[1])
    src = b.inputs["Base Color"].links[0].from_socket
    hl = N.new("ShaderNodeMix"); hl.data_type = "RGBA"; hl.blend_type = "SCREEN"
    hf = N.new("ShaderNodeMath"); hf.operation = "MULTIPLY"; hf.inputs[1].default_value = 0.55 * k; L(rm.outputs[0], hf.inputs[0]); L(hf.outputs[0], hl.inputs["Factor"])
    L(src, hl.inputs["A"]); [x for x in hl.inputs if x.identifier == "B_Color"][0].default_value = (0.20, 0.21, 0.27, 1.0)
    L(hl.outputs["Result"], b.inputs["Base Color"])
    ro = N.new("ShaderNodeMapRange"); ro.inputs["To Min"].default_value = 0.72; ro.inputs["To Max"].default_value = 0.34; L(rm.outputs[0], ro.inputs["Value"])
    L(ro.outputs["Result"], b.inputs["Roughness"])
    sp = N.new("ShaderNodeMapRange"); sp.inputs["To Min"].default_value = 0.25; sp.inputs["To Max"].default_value = 0.75; L(rm.outputs[0], sp.inputs["Value"])
    L(sp.outputs["Result"], b.inputs["Specular IOR Level"])
    return True


def hoof_bones(arm): return [b for b in ("FF.L", "FF.R", "BF.L", "BF.R", "FFB.L", "FFB.R") if b in arm.pose.bones]


def bake_walk(arm, track, gait_v, act="Walk", base_act="Idle", phase0=0.0, NF=132):
    """r4crowd.Crowd.bake for one walking cow (copied, plus a start phase so no two cows step in lockstep):
    track = [(f, Vector xy, yaw)]; the gait phase advances by the ground actually covered / gait_v (feet planted)."""
    ag, ab = R4.cow_act(act), R4.cow_act(base_act)
    af0, af1 = ag.frame_range; Lc = af1 - af0
    top = R4.top_of(arm); R0 = top.rotation_euler.z; yaw0 = track[0][2]
    ad = arm.animation_data or arm.animation_data_create(); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    if ab: R4._strip(ad, ab, 1, NF, 0, "base")
    tr = ad.nla_tracks.new(); st = tr.strips.new("walk", 1, ag); st.repeat = max(1.0, NF / Lc + 4); st.blend_in = 0; st.blend_out = 0
    st.use_animated_time = True; st.use_animated_influence = True
    prev = None; ph = phase0 % Lc; pph = ph
    for f, p, y, z in track:
        top.location = Vector((p.x, p.y, z)); top.keyframe_insert("location", frame=f)
        top.rotation_euler.z = R0 + (y - yaw0); top.keyframe_insert("rotation_euler", index=2, frame=f)
        spd = (p - prev).length if prev is not None else 0.0
        ph += spd / max(1e-4, gait_v)
        if prev is not None and math.floor(ph / Lc) > math.floor(pph / Lc):
            kL = math.floor(ph / Lc) * Lc; tw = f - 1 + (kL - pph) / max(1e-6, ph - pph)
            st.strip_time = af1; st.keyframe_insert("strip_time", frame=tw - 0.002)
            st.strip_time = af0; st.keyframe_insert("strip_time", frame=tw + 0.002)
        st.strip_time = af0 + (ph % Lc); st.keyframe_insert("strip_time", frame=f)
        st.influence = 1.0; st.keyframe_insert("influence", frame=f)
        prev = p.copy(); pph = ph
    fc_ = None
    try:
        for fc in ad.nla_tracks[-1].strips[0].fcurves:
            if fc.data_path == "strip_time":
                for k_ in fc.keyframe_points: k_.interpolation = "LINEAR"
    except Exception: pass
    return Lc


# ================================================================ soft cards (s1b_c_stage.py copy)
def soft_mat(name, col, strength, img=None, tint=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    for n in list(N): N.remove(n)
    va = N.new("ShaderNodeValue"); va.name = "A"; va.outputs[0].default_value = 1.0
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
    if img is None:
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2, 2, 2); mp.inputs["Location"].default_value = (-1, -1, 0)
        gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; Lk(tc.outputs["UV"], mp.inputs["Vector"]); Lk(mp.outputs["Vector"], gr.inputs["Vector"])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; Lk(tc.outputs["UV"], nz.inputs["Vector"])
        mu0 = N.new("ShaderNodeMath"); mu0.operation = "MULTIPLY"; Lk(gr.outputs["Fac"], mu0.inputs[0]); Lk(nz.outputs["Fac"], mu0.inputs[1])
        pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.3; Lk(mu0.outputs[0], pw.inputs[0]); alpha = pw.outputs[0]
        em.inputs["Color"].default_value = tuple(S.lin(col)[:3]) + (1.0,)
    else:
        tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.extension = "CLIP"
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        Lk(tx.outputs["Color"], [x for x in mx.inputs if x.identifier == "A_Color"][0]); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = tuple(S.lin(tint or col)[:3]) + (1.0,)
        Lk(mx.outputs[2], em.inputs["Color"]); alpha = tx.outputs["Alpha"]
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; Lk(alpha, mu.inputs[0]); Lk(va.outputs[0], mu.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); Lk(mu.outputs[0], ms.inputs[0]); Lk(tr.outputs[0], ms.inputs[1]); Lk(em.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); Lk(ms.outputs[0], out.inputs["Surface"]); return m, va


def cam_only(o):
    for at_ in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(o, at_, False)


def card(name, w, h, mat, cam_vis_only=True):
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if cam_vis_only: cam_only(o)
    o.rotation_mode = "QUATERNION"; return o


# ================================================================ the lantern card + its pole
def _img_from(name, arr):
    h, w = arr.shape[:2]; im = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=True)
    im.pixels.foreach_set(arr.astype(np.float32).ravel()); im.pack(); return im


def lantern_card(name="lantern", H=0.36):
    """a hand-drawn style hurricane lantern on a card: iron cap + wire bail, a glowing glass globe with a flame, a tin
    base; ink outline. The card is turned to face the camera every frame (cards rule). Returns the object (origin at
    the bail top, where it hangs from the pole)."""
    W_, H_ = 96, 160; y, x = np.mgrid[0:H_, 0:W_].astype(np.float32); x = (x + 0.5) / W_ - 0.5; y = (y + 0.5) / H_   # y up 0..1 (Blender pixel rows run bottom-up)
    col = np.zeros((H_, W_, 4), np.float32); glow = np.zeros((H_, W_), np.float32)
    ink = np.array([0.012, 0.009, 0.016]); iron = np.array([0.05, 0.045, 0.05]); tin = np.array([0.12, 0.07, 0.035])
    def put(mask, c, a=1.0): col[mask, :3] = c; col[mask, 3] = a
    # bail (wire loop) at the top
    r_ = np.hypot(x / 0.28, (y - 0.86) / 0.12); put((np.abs(r_ - 1) < 0.12) & (y > 0.86), ink)
    # cap
    cap = (np.abs(x) < 0.36 - (y - 0.72) * 1.2) & (y > 0.72) & (y < 0.86); put(cap, iron)
    # glass globe (ellipse) with flame
    ge = (x / 0.38) ** 2 + ((y - 0.5) / 0.22) ** 2; g = ge < 1.0
    put(g, np.array([1.0, 0.78, 0.42])); glow[g] = np.clip(1.25 - ge, 0.25, 1.0)[g]
    fl = ((x / 0.07) ** 2 + ((y - 0.48) / 0.12) ** 2) < 1.0; put(fl, np.array([1.0, 0.95, 0.75])); glow[fl] = 2.2
    put(g & (np.abs(ge - 1) < 0.12), ink)
    for xx in (-0.22, 0.22): put((np.abs(x - xx) < 0.025) & (y > 0.3) & (y < 0.72), ink)   # guard wires
    base = (np.abs(x) < 0.4) & (y > 0.16) & (y < 0.3); put(base, tin)
    put(((np.abs(np.abs(x) - 0.4) < 0.03) & (y > 0.16) & (y < 0.3)) | ((np.abs(y - 0.16) < 0.02) & (np.abs(x) < 0.4)), ink)
    im = _img_from(name + "_img", col); gm = _img_from(name + "_glow", np.dstack([glow, glow, glow, np.ones_like(glow)]))
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    tx = N.new("ShaderNodeTexImage"); tx.image = im; tx.interpolation = "Closest" if False else "Linear"; tx.extension = "CLIP"
    tg = N.new("ShaderNodeTexImage"); tg.image = gm; tg.image.colorspace_settings.name = "Non-Color"; tg.extension = "CLIP"
    bs = N.new("ShaderNodeBsdfDiffuse"); L(tx.outputs["Color"], bs.inputs["Color"])
    em = N.new("ShaderNodeEmission"); L(tx.outputs["Color"], em.inputs["Color"])
    gs = N.new("ShaderNodeMath"); gs.operation = "MULTIPLY"; gs.inputs[1].default_value = 6.0; L(tg.outputs["Color"], gs.inputs[0]); L(gs.outputs[0], em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(bs.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); L(tx.outputs["Alpha"], ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(ad.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L(ms.outputs[0], out.inputs["Surface"])
    w = H * W_ / H_
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, -H, 0), (w / 2, -H, 0), (w / 2, 0, 0), (-w / 2, 0, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.rotation_mode = "QUATERNION"; o.visible_shadow = False
    return o


def tube_curve(name, mat, r, n=3):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(n - 1); cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o); return o


def set_curve(o, pts):
    bp = o.data.splines[0].bezier_points
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(len(pts) - 1, i + 1)]; t = (b - a) * 0.22
        bp[i].co = p; bp[i].handle_left_type = bp[i].handle_right_type = "FREE"; bp[i].handle_left = p - t; bp[i].handle_right = p + t


# ================================================================ the vulture (new animal; bird_mesh grown up)
def _mat(name, hexc, rough=0.7, coat=0.0, bumpn=0.0, bscale=40.0, emit=None, estr=0.0):
    import props_lib as P
    return P.solid_mat(name, hexc, rough=rough, coat=coat, bumpn=bumpn, bscale=bscale, emit=emit, estr=estr)


def _ell(name, c, r, mat, parent, seg=24, ring=14, rot=None):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=1.0)
    R = rot.to_matrix() if rot is not None else Matrix.Identity(3)
    for v in bm.verts: v.co = Vector(c) + R @ Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    return o


def _plate(name, outline, th, mat, parent):
    """a flat feather plate from a 2D outline (x, y) in the parent's xy plane, thickness th (z)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    top = [bm.verts.new((x, y, th / 2)) for x, y in outline]; bot = [bm.verts.new((x, y, -th / 2)) for x, y in outline]
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    n = len(outline)
    for i in range(n): bm.faces.new((top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    return o


def _feather_mat(name, base, tip):
    """dark brown-black flight feathers: barb streaks along the feather (wave texture in object space) as colour + bump,
    a slightly lighter grey-brown toward the trailing edge"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = 9.0; wv.inputs["Distortion"].default_value = 2.0; wv.inputs["Detail"].default_value = 3.0; L(tc.outputs["Object"], wv.inputs["Vector"])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = S.lin(base); cr.color_ramp.elements[1].color = S.lin(tip); L(wv.outputs["Fac"], cr.inputs[0])
    L(cr.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6; b.inputs["Coat Weight"].default_value = 0.15
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; L(wv.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def vulture(name="vult"):
    """the turkey vulture (sheet s3): dark brown-black body, bald wrinkled red head, a white ruff, hunched shoulders,
    googly eyes, wingspan ~1.75 m. Local axes: +X forward, +Y the bird's left, +Z up; origin between the feet.
    Pivots: <name>_body (lean), <name>_head (neck pitch), <name>_wingL/R (shoulder: flap about X, fold about Z),
    <name>_handL/R (wrist). Returns dict of the objects."""
    col = bpy.context.scene.collection
    def emp(nm, loc, parent):
        e = bpy.data.objects.new(nm, None); col.objects.link(e); e.parent = parent; e.location = loc; e.rotation_mode = "XYZ"; e.empty_display_size = 0.05; return e
    root = emp(name, (0, 0, 0), None); root.rotation_mode = "QUATERNION"
    body = emp(name + "_body", (0, 0, 0.16), root)
    m_body = _feather_mat(name + "_bodyfeather", "#231b19", "#3a2e28"); m_wing = _feather_mat(name + "_wingfeather", "#1e1716", "#4a3e36")
    m_head = _mat(name + "_skin", "#b8402c", rough=0.55, bumpn=0.8, bscale=60.0); m_ruff = _mat(name + "_ruff", "#e6ddcc", rough=0.9, bumpn=0.4, bscale=90.0)
    m_beak = _mat(name + "_beak", "#e2d2a8", rough=0.4, coat=0.3); m_leg = _mat(name + "_leg", "#9a8c80", rough=0.7)
    m_white = bpy.data.materials.get("eyewhite") or _mat("eyewhite_v", "#fbf8f0", rough=0.3, coat=0.4); m_iris = bpy.data.materials.get("iris") or _mat("iris_v", "#24140c", rough=0.1, coat=1.0)
    parts = []
    parts.append(_ell(name + "_torso", (0.0, 0, 0.22), (0.27, 0.17, 0.19), m_body, body, rot=Euler((0, math.radians(-18), 0))))   # hunched: front up
    parts.append(_ell(name + "_hump", (0.06, 0, 0.36), (0.16, 0.18, 0.09), m_body, body))                                          # hunched shoulders
    tail = _plate(name + "_tail", [(-0.2, -0.09), (-0.48, -0.13), (-0.52, 0.0), (-0.48, 0.13), (-0.2, 0.09)], 0.025, m_wing, body); tail.location = (0, 0, 0.2); tail.rotation_euler = (0, math.radians(14), 0); parts.append(tail)
    ruff = _ell(name + "_ruff", (0.2, 0, 0.36), (0.09, 0.13, 0.1), m_ruff, body); parts.append(ruff)
    head = emp(name + "_head", (0.22, 0, 0.38), body)
    parts.append(_ell(name + "_neck", (0.06, 0, 0.06), (0.07, 0.05, 0.06), m_head, head))
    parts.append(_ell(name + "_skull", (0.14, 0, 0.12), (0.085, 0.065, 0.07), m_head, head))
    bk = bpy.data.meshes.new(name + "_beak"); bm = bmesh.new()   # hooked beak: a tapering, down-curving cone
    rings = []
    for i in range(7):
        t = i / 6; c = Vector((0.2 + 0.1 * t, 0, 0.11 - 0.035 * t * t)); r = 0.026 * (1 - 0.85 * t)
        rings.append([bm.verts.new(c + Vector((0, r * math.cos(a), r * 0.8 * math.sin(a)))) for a in [k * 2 * math.pi / 8 for k in range(8)]])
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(8): bm.faces.new((a_[k], a_[(k + 1) % 8], b_[(k + 1) % 8], b_[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bm.to_mesh(bk); bm.free(); bk.materials.append(m_beak); bo = bpy.data.objects.new(name + "_beak", bk); col.objects.link(bo); bo.parent = head; parts.append(bo)
    for sd in (1, -1):   # googly eyes: big whites, small pupils
        e = _ell(name + "_eye%d" % sd, (0.16, sd * 0.05, 0.155), (0.034, 0.03, 0.034), m_white, head); parts.append(e)
        p = _ell(name + "_pupil%d" % sd, (0.186, sd * 0.066, 0.158), (0.012, 0.012, 0.014), m_iris, head)
    W = {}
    for sd, s_ in ((1, "L"), (-1, "R")):
        sh = emp(name + "_wing" + s_, (0.06, sd * 0.15, 0.36), body)
        inner = [(0.12, 0.0), (0.14, sd * 0.32), (-0.2, sd * 0.38), (-0.24, sd * 0.06), (-0.1, 0.0)]
        if sd < 0: inner = list(reversed(inner))
        parts.append(_plate(name + "_wingin" + s_, inner, 0.03, m_wing, sh))
        hd = emp(name + "_hand" + s_, (0.0, sd * 0.33, 0.0), sh)
        outer = [(0.13, 0.0), (0.12, sd * 0.22), (-0.16, sd * 0.24), (-0.2, sd * 0.02)]
        if sd < 0: outer = list(reversed(outer))
        parts.append(_plate(name + "_wingout" + s_, outer, 0.025, m_wing, hd))
        for k in range(5):   # the fingered primaries splaying off the wing tip
            a = math.radians(-8 + 9 * k); x0 = 0.1 - 0.06 * k; y0 = sd * (0.22 + 0.005 * k)
            L_ = 0.18 + 0.02 * (2 - abs(k - 2)); dx, dy = -math.sin(a) * L_, sd * math.cos(a) * L_
            fo = [(x0 + 0.02, y0), (x0 + dx + 0.008, y0 + dy), (x0 + dx - 0.012, y0 + dy * 0.98), (x0 - 0.03, y0)]
            if sd < 0: fo = list(reversed(fo))
            parts.append(_plate(name + "_prim%s%d" % (s_, k), fo, 0.012, m_wing, hd))
        W[s_] = (sh, hd)
    for sd in (1, -1):   # legs + toes, origin at the hip (so they can tuck back in flight / reach forward to land)
        lg = bpy.data.meshes.new(name + "_leg"); bm = bmesh.new(); H0 = Vector((0.02, sd * 0.07, 0.2))
        def seg(a, b, r):
            a = Vector(a) - H0; b = Vector(b) - H0
            d = (b - a); n = 6; q = Vector((0, 0, 1)).rotation_difference(d.normalized())
            ra = [bm.verts.new(a + q @ Vector((r * math.cos(t), r * math.sin(t), 0))) for t in [k * 2 * math.pi / n for k in range(n)]]
            rb = [bm.verts.new(b + q @ Vector((r * 0.8 * math.cos(t), r * 0.8 * math.sin(t), 0))) for t in [k * 2 * math.pi / n for k in range(n)]]
            for k in range(n): bm.faces.new((ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]))
        seg((0.02, sd * 0.07, 0.2), (0.0, sd * 0.07, 0.015), 0.018)
        for a in (-30, 0, 30): seg((0.0, sd * 0.07, 0.015), (0.08 * math.cos(math.radians(a)), sd * 0.07 + 0.08 * math.sin(math.radians(a)), 0.0), 0.009)
        seg((0.0, sd * 0.07, 0.015), (-0.05, sd * 0.07, 0.0), 0.009)
        bm.to_mesh(lg); bm.free(); lg.materials.append(m_leg); lo = bpy.data.objects.new(name + "_leg%d" % sd, lg); col.objects.link(lo); lo.parent = root
        lo.location = H0; lo.rotation_mode = "XYZ"; parts.append(lo)
    for o in parts:
        try: TC.add_ink(o, 0.008)
        except Exception: pass
    return dict(root=root, body=body, head=head, W=W, parts=parts)


def vulture_pose(V, flap=0.0, fold=0.0, spread=1.0, head_pitch=0.0, body_pitch=0.0, crouch=0.0, leg_ang=0.0, head_yaw=0.0):
    """flap: shoulder angle (rad, + = wings up); fold 0..1 (1 = tucked along the body, perched); head_pitch (rad, + = beak
    down); body_pitch (rad, + = nose down); crouch 0..1 lowers the body over the feet; leg_ang (rad, + = feet swung back /
    tucked, - = reaching forward to land); head_yaw (rad, + = to its left)"""
    V["body"].rotation_euler = (0, body_pitch, 0); V["body"].location = (0, 0, 0.16 - 0.06 * crouch)
    V["head"].rotation_euler = (0, head_pitch, head_yaw)
    for s_, sd in (("L", 1), ("R", -1)):
        sh, hd = V["W"][s_]
        # t2: the fold turned the wings FORWARD (planks sticking out past the beak); folded wings lie back along the body
        sh.rotation_euler = (sd * (flap * (1 - fold) + math.radians(-12) * fold), math.radians(-6) * fold, sd * math.radians(92) * fold)
        hd.rotation_euler = (sd * (0.35 * flap * (1 - fold) - 0.1 * (1 - spread)), 0, sd * (math.radians(6) * fold - math.radians(35) * (1 - spread) * (1 - fold)))
    for o in V["parts"]:
        if "_leg" in o.name: o.rotation_euler = (0, leg_ang, 0)


def vulture_points(V, step=1):
    """world points of every vulture part (for gap / lens clearance checks)"""
    bpy.context.view_layer.update(); out = []
    for o in V["parts"]:
        if o.type != "MESH": continue
        mw = o.matrix_world
        out += [mw @ v.co for v in list(o.data.vertices)[::step]]
    return out


# ================================================================ walk gait speed (least-squares over the whole stance)
def walk_gait_v(arm, act_name="Walk", bones=("FF.L", "FF.R", "BF.L", "BF.R")):
    """r4lib.cow_speed takes the MAX per-frame hoof travel in stance: for the slow walk that over-reads the gait speed and
    the hooves skate forward (S3 sim: 29 mm/frame). Here: every stance step d_i of every hoof; the play rate r that
    minimises sum (v - r d_i)^2 gives gait_v = sum d^2 / sum d (metres per action frame)."""
    sc = bpy.context.scene; act = R4.cow_act(act_name); ad = arm.animation_data
    keep = (ad.action, [(t, t.mute) for t in ad.nla_tracks])
    for t in ad.nla_tracks: t.mute = True
    ad.action = act
    if getattr(ad, "action_slot", None) is None and len(getattr(act, "slots", [])): ad.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1]); D = []
    for fb in bones:
        if fb not in arm.pose.bones: continue
        pts = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f); bpy.context.view_layer.update(); pts.append(arm.matrix_world @ arm.pose.bones[fb].head)
        zmin = min(p.z for p in pts)
        for i in range(len(pts) - 1):
            if pts[i].z < zmin + 0.02 and pts[i + 1].z < zmin + 0.02:
                d = pts[i] - pts[i + 1]; d.z = 0; D.append(d.length)
    ad.action = keep[0]
    for t, m in keep[1]: t.mute = m
    s1 = sum(D); s2 = sum(d * d for d in D)
    return (s2 / s1 if s1 > 1e-6 else 0.05), D
