"""01 salted cows: the nine sets (S1-S9), Blender 5.3 / Cycles. Imported by build_shot.py.
Real CC0 textures (assets/<id>/Diffuse, nor_gl, Rough) on code-built geometry, Poly Haven models where one fits, one key
light per setting (sun / moon / fire / window) plus the HDRI sky, a homogeneous haze volume for aerial depth and god rays,
low heterogeneous mist where the shot list asks for it, and floating dust motes.

Layout (metres, z up, ground z = 0 near the action):
  S1/S3 corral: fence ring centre (0, 27) radius 22 (near side y = 5); wagon at (0, 1.2) facing +X, rear toward the fence,
        salt pile at (0, 3.6); herd inside, packed toward the salt. S2 campfire at (-13, -7) outside the corral.
  S4/S5 river: fence along x at y = 0 with the gate at x = 0, herd on -y, river y = 5..25 flowing along x, sun low at -y.
  S6 market: platform scale centre (0, 0) 4.4 x 2.6, dial housing at x = -3.1, facades along y = 15, pens either side.
  S7 road: dirt road from (0, -30) along +y, skyline ~1 km ahead in haze.
  S8 exchange hall: interior 34 x 22 x 13, windows on -x wall; S9 belly cutaway: warm studio void.
build(name, **opt) -> dict(key=<empty at the key light for the card shading>, gz=ground height fn, a=anchors)"""
import bpy, bmesh, math, os, sys, random, glob
from mathutils import Vector, Matrix, Euler, Quaternion, noise

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(HERE, "cow3d")):
    if p not in sys.path: sys.path.insert(0, p)
import props_lib as P
import toon_cow as TC
import farm as F
A = os.path.join(ROOT, "assets"); TEX = os.path.join(HERE, "tex")


def lin(h, a=1.0):
    h = h.lstrip("#"); return tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)) + (a,)


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o); return o


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.location = loc; return link(e)


# ============================================================== render + light
def render_settings(samples=160, w=1080, h=1920):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
        for d in pr.devices: d.use = True
    except Exception as e: print("gpu", e)
    sc.cycles.samples = samples; sc.cycles.seed = 0; sc.cycles.use_animated_seed = False
    sc.cycles.use_adaptive_sampling = False   # flicker lock: every pixel the same sample count
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    try: sc.cycles.denoising_prefilter = "ACCURATE"; sc.cycles.denoising_quality = "HIGH"
    except Exception: pass
    sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 8
    sc.cycles.volume_bounces = 1; sc.cycles.transparent_max_bounces = 32
    sc.cycles.sample_clamp_indirect = 8.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.use_motion_blur = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    sc.render.film_transparent = False


def hdri_sun_az(img):
    """azimuth (deg, Blender world, before rotation) of the brightest pixel in the upper half of an equirect HDRI"""
    import numpy as np
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    lum = px[h // 2:, :, 0] + px[h // 2:, :, 1] + px[h // 2:, :, 2]
    j, i = np.unravel_index(np.argmax(lum), lum.shape)
    th = ((i + 0.5) / w - 0.5) * 2 * math.pi
    return math.degrees(math.pi - th)


SKY = {"az": None}   # r3d: azimuth the sky picture's OWN sun really sits at, after rotation (sun lamps follow it)


def sky_sun_az(default):
    return SKY["az"] if SKY["az"] is not None else default


def sky(hdri, strength=1.0, rot=0.0, tint=None, sky_only=None, sun_az=None, sat=1.0, grad=None):
    """HDRI world. sky_only: (strength the camera sees, strength the lighting gets) - lets a dusk sky read rich on screen
    without flooding the set with fill"""
    sc = bpy.context.scene; w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes; L = nt.links.new
    bg = N["Background"]; out = N["World Output"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    env = N.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(A, "dl_hdri", hdri), check_existing=True)
    if sun_az is not None:
        rot = hdri_sun_az(env.image) - sun_az; mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot)); print("sky rot", round(rot, 1))
    # r3d: hdri_sun_az() is 180 deg off Cycles' equirect convention (u = (pi - az) / 2pi), so the sky's sun has really been
    # sitting OPPOSITE sun_az. The approved backgrounds keep their rotation; the sun LAMPS now move to where the sky's sun is.
    SKY["az"] = ((hdri_sun_az(env.image) + 180.0 - rot + 180.0) % 360.0) - 180.0; print("sky sun really at az", round(SKY["az"], 1), flush=True)
    L(tc.outputs["Generated"], mp.inputs["Vector"]); L(mp.outputs["Vector"], env.inputs["Vector"])
    col = env.outputs["Color"]
    if tint:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        L(col, mx.inputs["A"]); mx.inputs["B"].default_value = lin(tint); col = mx.outputs["Result"]
    # r3d light rule: the sky lights the set softly but its sun hotspot is clipped out of the LIGHTING (the camera still sees it),
    # so only the one sun lamp draws crisp shadows - never a second set from the picture's own sun
    clampn = N.new("ShaderNodeVectorMath"); clampn.operation = "MINIMUM"; L(col, clampn.inputs[0]); clampn.inputs[1].default_value = (3.0, 3.0, 3.0)
    L(clampn.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = strength
    if sky_only:
        cs = col
        if sat != 1.0:
            hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; L(col, hs.inputs["Color"]); cs = hs.outputs["Color"]
        if grad:   # a painted vertical gradient multiplied in: deeper colour overhead, warm glow at the horizon
            sx = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Generated"], sx.inputs[0])
            cr = N.new("ShaderNodeValToRGB"); L(sx.outputs["Z"], cr.inputs[0])
            e = cr.color_ramp.elements; e[0].position = 0.5; e[0].color = lin(grad[0]); e[1].position = 0.75; e[1].color = lin(grad[2])
            ee = e.new(0.53); ee.color = lin(grad[1])
            mm = N.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs["Factor"].default_value = 1.0
            L(cs, mm.inputs["A"]); L(cr.outputs["Color"], mm.inputs["B"]); cs = mm.outputs["Result"]
        bg2 = N.new("ShaderNodeBackground"); L(cs, bg2.inputs["Color"]); bg.inputs["Strength"].default_value = sky_only[1]; bg2.inputs["Strength"].default_value = sky_only[0]
        lp = N.new("ShaderNodeLightPath"); ms = N.new("ShaderNodeMixShader")
        L(lp.outputs["Is Camera Ray"], ms.inputs[0]); L(bg.outputs[0], ms.inputs[1]); L(bg2.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs["Surface"])
    else:   # the camera sees the unclipped sky, the lighting gets the clipped one
        bg2 = N.new("ShaderNodeBackground"); L(col, bg2.inputs["Color"]); bg2.inputs["Strength"].default_value = strength
        lp = N.new("ShaderNodeLightPath"); ms = N.new("ShaderNodeMixShader")
        L(lp.outputs["Is Camera Ray"], ms.inputs[0]); L(bg.outputs[0], ms.inputs[1]); L(bg2.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs["Surface"])
    return w


def star_dome(center=(0, 0, 0), n=9000, dist=880.0, seed=21, name="stars"):
    import numpy as np
    """r3c (user 2026-11-29: "I would maybe add more stars in the sky"): a dome of real point stars - most faint, some
    brighter, a few big warm/blue ones, a denser milky band across the sky. Seen by the camera only (lights nothing)."""
    rng = np.random.default_rng(seed); cx, cy, cz = center
    k = rng.random(n); band = rng.random(n) < 0.42
    az = rng.uniform(0, 2 * np.pi, n); el = np.arcsin(rng.uniform(0.06, 1.0, n))
    az = np.where(band, rng.normal(2.1, 0.22, n) + 0.9 * np.sin(el * 2.0), az)              # the milky band: a soft arch
    el = np.where(band, np.arcsin(rng.uniform(0.08, 0.95, n)), el)
    d = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], 1) * dist
    sz = np.where(k > 0.985, rng.uniform(1.0, 1.5, n), np.where(k > 0.9, rng.uniform(0.6, 0.9, n), rng.uniform(0.3, 0.55, n)))   # r3c: were snow-flake sized
    V, F = [], []
    up = np.array([0, 0, 1.0])
    for i in range(n):
        p = d[i]; nrm = p / dist; t = np.cross(nrm, up); t /= (np.linalg.norm(t) + 1e-9); b = np.cross(nrm, t); r = sz[i]
        j = len(V); V += [tuple(p + (t * np.cos(a) + b * np.sin(a)) * r + np.array(center)) for a in (0.0, 2.094, 4.189)]; F.append((j, j + 1, j + 2))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F)
    col = me.color_attributes.new("sc", "FLOAT_COLOR", "POINT")
    for i in range(n):
        br = 0.12 + 0.88 * k[i] ** 5; tint = (1.0, 0.86, 0.7) if rng.random() < 0.12 else ((0.75, 0.85, 1.0) if rng.random() < 0.2 else (1.0, 1.0, 1.0))
        for v in range(3): col.data[i * 3 + v].color = (tint[0] * br, tint[1] * br, tint[2] * br, 1.0)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
    for x in list(N): N.remove(x)
    a = N.new("ShaderNodeAttribute"); a.attribute_name = "sc"; e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = 14.0
    o_ = N.new("ShaderNodeOutputMaterial"); nt.links.new(a.outputs["Color"], e.inputs["Color"]); nt.links.new(e.outputs[0], o_.inputs["Surface"])
    me.materials.append(m); ob = link(bpy.data.objects.new(name, me))
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"): setattr(ob, attr, False)
    return ob


def moon_disc(az, el, center=(0, 0, 0), dist=650.0, R=22.0, strength=5.0, name="moon_disc"):
    """r3 (user: "put a moon in the sky with moon markings"): a big storybook moon (LRO colour map, maria pushed darker
    so the markings read), glowing, far out at azimuth az / elevation el as seen from center"""
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=R, location=Vector(center) + d * dist); o = bpy.context.active_object; o.name = name
    o.rotation_euler = (0, 0, math.radians(az) + math.pi)   # the near side faces the camp
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; N.remove(N["Principled BSDF"])
    tx = N.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(os.path.join(A, "nasa_moon", "lroc_color_2k.jpg"))
    bc = N.new("ShaderNodeBrightContrast"); bc.inputs["Contrast"].default_value = 0.55; bc.inputs["Bright"].default_value = 0.05; L(tx.outputs["Color"], bc.inputs["Color"])
    tint = N.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 1.0
    L(bc.outputs["Color"], [x for x in tint.inputs if x.identifier == "A_Color"][0]); [x for x in tint.inputs if x.identifier == "B_Color"][0].default_value = lin("#fff2dc")
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength; L(tint.outputs[2], em.inputs["Color"])
    L(em.outputs[0], N["Material Output"].inputs["Surface"]); o.data.materials.append(m)
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    return o


def sun(az, el, energy, color="#ffffff", angle=1.5, name="sun", shadow=True):
    """sun coming FROM azimuth az (deg, 0 = +X, 90 = +Y) at elevation el (deg). shadow=False -> a fill: it lights, casts nothing
    (r3d, user: "extra suns are ok if they don't make shadows... shadows in both directions don't make sense")"""
    ld = bpy.data.lights.new(name, "SUN"); ld.energy = energy; ld.color = lin(color)[:3]; ld.angle = math.radians(angle); ld.use_shadow = shadow
    o = link(bpy.data.objects.new(name, ld))
    d = -Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("-Z", "Y")
    o["dir_from"] = tuple(-d)
    return o


KEY_ANGLE = 2.5   # r3d soft-light pass (user: "too dark now and the shadows are too harsh"): the sun's disc a little wider -> soft-edged
                  # shadows, still ONE direction (crisp enough to read, under the 30 deg "hard" line)


def bounce_fill(key_s, frac=0.4, color="#ffd8b8", el=22.0):
    """r3d soft-light pass: what really fills a sunlit scene's shadows - light bounced off the sunlit ground/sky on the side
    AWAY from the sun. One broad (60 deg) weak sun from that side: it lifts the faces the camera sees when it looks toward
    the sun; its shadow is only a faint diffuse darkening, never a second crisp shadow (one_shadow_check enforces <= 0.5 key)"""
    az = math.degrees(math.atan2(key_s["dir_from"][1], key_s["dir_from"][0]))
    return sun(az + 180.0, el, key_s.data.energy * frac, color, angle=60.0, name="bounce_fill")


def one_shadow_check():
    """r3d light rule (user 2026-11-29): ONE sun or moon draws the crisp shadows. Ambient fills may cast shadows, but only soft
    diffuse ones (a broad sun, angle >= 30 deg, weaker than the key) - never a second crisp sun-shadow. Lamps and fires are a
    different kind of light (point/area) with softer, weaker shadows. Prints a loud warning if two hard suns exist."""
    suns = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type == "SUN" and o.data.use_shadow and o.data.energy > 0]
    hard = [o for o in suns if math.degrees(o.data.angle) < 30.0]
    key_e = max([o.data.energy for o in hard] or [0.0])
    weak_ok = all(o.data.energy <= 0.5 * key_e for o in suns if o not in hard) if key_e else True
    ok = len(hard) <= 1 and weak_ok
    print(("ONE-SHADOW OK " if ok else "!!! LIGHT RULE BROKEN: ") + "hard=%s soft=%s" % ([o.name for o in hard], [o.name for o in suns if o not in hard]), flush=True); return ok


def point(loc, energy, color, radius=0.1, name="pt"):
    ld = bpy.data.lights.new(name, "POINT"); ld.energy = energy; ld.color = lin(color)[:3]; ld.shadow_soft_size = radius
    o = link(bpy.data.objects.new(name, ld)); o.location = loc; return o


def key_from_sun(s, dist=60.0, at=(0, 0, 1)):
    return empty("fire_key", Vector(at) + Vector(s["dir_from"]) * dist)


def haze(center, size, density, color="#ffffff", aniso=0.55, name="haze"):
    """homogeneous scattering box: aerial depth + god rays from the key light"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center); o = bpy.context.active_object; o.name = name; o.scale = size
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = density; v.inputs["Color"].default_value = lin(color)
    v.inputs["Anisotropy"].default_value = aniso
    nt.links.new(v.outputs[0], nt.nodes["Material Output"].inputs["Volume"]); o.data.materials.append(m)
    o.visible_shadow = False
    return o


def mist(center, size, density, height, color="#ffffff", scale=0.08, aniso=0.4, name="mist"):
    """low ground mist: noise density fading out with height above the box bottom"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center); o = bpy.context.active_object; o.name = name; o.scale = size
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; N.remove(N["Principled BSDF"])
    v = N.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = lin(color); v.inputs["Anisotropy"].default_value = aniso
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 3.0
    wp = N.new("ShaderNodeNewGeometry"); sx = N.new("ShaderNodeSeparateXYZ"); L(wp.outputs["Position"], sx.inputs[0]); L(wp.outputs["Position"], nz.inputs["Vector"])
    hz = N.new("ShaderNodeMapRange"); hz.inputs["From Min"].default_value = center[2] - size[2] / 2; hz.inputs["From Max"].default_value = center[2] - size[2] / 2 + height
    hz.inputs["To Min"].default_value = 1.0; hz.inputs["To Max"].default_value = 0.0; L(sx.outputs["Z"], hz.inputs["Value"])
    nr = N.new("ShaderNodeMapRange"); nr.inputs["From Min"].default_value = 0.42; nr.inputs["From Max"].default_value = 0.68; L(nz.outputs["Fac"], nr.inputs["Value"])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(hz.outputs["Result"], mu.inputs[0]); L(nr.outputs["Result"], mu.inputs[1])
    md = N.new("ShaderNodeMath"); md.operation = "MULTIPLY"; md.inputs[1].default_value = density; L(mu.outputs[0], md.inputs[0])
    L(md.outputs[0], v.inputs["Density"]); L(v.outputs[0], N["Material Output"].inputs["Volume"]); o.data.materials.append(m); o.visible_shadow = False
    return o


_ICO = None


def chunk_mesh(name, centers, radii, squash=None):
    """many small icospheres in one mesh, built with numpy (fast for tens of thousands)"""
    global _ICO
    import numpy as np
    if _ICO is None:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        _ICO = (np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces])); bm.free()
    V0, F0 = _ICO; n = len(centers); C = np.array(centers, float); Rr = np.array(radii, float)[:, None, None]
    V = V0[None, :, :] * Rr
    if squash is not None: V[:, :, 2] *= np.array(squash)[:, None]
    V = (V + C[:, None, :]).reshape(-1, 3)
    F = (F0[None, :, :] + (np.arange(n) * len(V0))[:, None, None]).reshape(-1, 3)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3)); me.update()   # r3: no validate (slow on 1M+ tris; the topology is built clean)
    return me


def motes(center, size, n, color="#fff2d8", r=(0.004, 0.012), seed=3, emit=0.6, name="motes"):
    """floating dust motes: tiny lit flecks (a soft self-glow so they sparkle in the rays and bokeh under DOF)"""
    rng = random.Random(seed)
    cs = [(center[0] + rng.uniform(-0.5, 0.5) * size[0], center[1] + rng.uniform(-0.5, 0.5) * size[1], center[2] + rng.uniform(-0.5, 0.5) * size[2]) for _ in range(n)]
    me = chunk_mesh(name, cs, [rng.uniform(*r) for _ in range(n)])
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color); b.inputs["Emission Color"].default_value = lin(color); b.inputs["Emission Strength"].default_value = emit
    b.inputs["Roughness"].default_value = 0.6; me.materials.append(m)
    o = link(bpy.data.objects.new(name, me)); o.visible_shadow = False; return o


# ============================================================== materials
def _img(path, nc=False):
    im = bpy.data.images.load(path, check_existing=True)
    if nc: im.colorspace_settings.name = "Non-Color"
    return im


def ground_mat(name, layers, haze_col=None, haze_d=(60, 700, 0.0)):
    """blended ground. layers: [(tex_id, tint_hex, tile_m, contrast)], blended by point attributes 'g1', 'g2' (0..1) broken
    up with noise. Two scales of each texture are mixed by a large noise so nothing tiles."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]; b.inputs["Specular IOR Level"].default_value = 0.25
    tc = N.new("ShaderNodeTexCoord"); xyz = tc.outputs["Object"]
    big = N.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.05; big.inputs["Detail"].default_value = 2; L(xyz, big.inputs["Vector"])
    cols, nrms, rghs = [], [], []
    for (tex, tint, tile, con) in layers:
        d = os.path.join(A, tex)
        outs = {}
        for kind, nc in (("Diffuse.jpg", False), ("nor_gl.jpg", True), ("Rough.jpg", True)):
            ss = []
            for k, (sc_, rot) in enumerate(((1.0, 0.0), (0.37, 1.1))):
                mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / (tile * sc_ if k else tile),) * 3; mp.inputs["Rotation"].default_value = (0, 0, rot)
                L(xyz, mp.inputs["Vector"]); t = N.new("ShaderNodeTexImage"); t.image = _img(os.path.join(d, kind), nc); L(mp.outputs[0], t.inputs["Vector"]); ss.append(t.outputs["Color"])
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L(big.outputs["Fac"], mx.inputs["Factor"]); L(ss[0], mx.inputs["A"]); L(ss[1], mx.inputs["B"])
            outs[kind] = mx.outputs["Result"]
        # tint: luminance-normalised texture times the colour, plus a little of the texture's own hue
        bw = N.new("ShaderNodeRGBToBW"); L(outs["Diffuse.jpg"], bw.inputs[0])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.5
        mr.inputs["To Min"].default_value = 1 - con; mr.inputs["To Max"].default_value = 1 + con; mr.clamp = False; L(bw.outputs[0], mr.inputs["Value"])
        tm = N.new("ShaderNodeVectorMath"); tm.operation = "SCALE"; tm.inputs[0].default_value = lin(tint)[:3]; L(mr.outputs["Result"], tm.inputs["Scale"])
        hue = N.new("ShaderNodeMix"); hue.data_type = "RGBA"; hue.inputs["Factor"].default_value = 0.25; L(tm.outputs[0], hue.inputs["A"])
        ow = N.new("ShaderNodeVectorMath"); ow.operation = "MULTIPLY"; L(outs["Diffuse.jpg"], ow.inputs[0]); ow.inputs[1].default_value = tuple(min(1.6, c * 2.2) for c in lin(tint)[:3])
        L(ow.outputs[0], hue.inputs["B"])
        cols.append(hue.outputs["Result"]); nrms.append(outs["nor_gl.jpg"]); rghs.append(outs["Rough.jpg"])
    def blend(socks, rgba=True):
        cur = socks[0]
        for k in range(1, len(socks)):
            at = N.new("ShaderNodeAttribute"); at.attribute_name = "g%d" % k; at.attribute_type = "GEOMETRY"
            nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.3; nz.inputs["Detail"].default_value = 6; L(xyz, nz.inputs["Vector"])
            ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.6; ad.inputs[2].default_value = -0.3; L(nz.outputs["Fac"], ad.inputs[0])
            su = N.new("ShaderNodeMath"); su.operation = "ADD"; L(at.outputs["Fac"], su.inputs[0]); L(ad.outputs[0], su.inputs[1])
            sm = N.new("ShaderNodeMapRange"); sm.interpolation_type = "SMOOTHSTEP"; sm.inputs["From Min"].default_value = 0.4; sm.inputs["From Max"].default_value = 0.6; L(su.outputs[0], sm.inputs["Value"])
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L(sm.outputs["Result"], mx.inputs["Factor"]); L(cur, mx.inputs["A"]); L(socks[k], mx.inputs["B"]); cur = mx.outputs["Result"]
        return cur
    L(blend(cols), b.inputs["Base Color"])
    nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.9; L(blend(nrms), nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.75; rr.inputs["To Max"].default_value = 1.0; bw2 = N.new("ShaderNodeRGBToBW"); L(blend(rghs), bw2.inputs[0]); L(bw2.outputs[0], rr.inputs["Value"])
    L(rr.outputs["Result"], b.inputs["Roughness"])
    if haze_col:
        _haze_mix(m, haze_col, haze_d)
    return m


def _haze_mix(m, col, d):
    """far things melt into the horizon colour (cheap aerial perspective on top of the haze volume)"""
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
    cd = N.new("ShaderNodeCameraData"); hf = N.new("ShaderNodeMapRange"); hf.interpolation_type = "SMOOTHSTEP"
    hf.inputs["From Min"].default_value = d[0]; hf.inputs["From Max"].default_value = d[1]; hf.inputs["To Min"].default_value = 0.0; hf.inputs["To Max"].default_value = d[2] if d[2] else 0.9
    L(cd.outputs["View Distance"], hf.inputs["Value"])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin(col); em.inputs["Strength"].default_value = 1.0
    mx = N.new("ShaderNodeMixShader"); L(hf.outputs["Result"], mx.inputs[0]); L(src, mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs["Surface"])


def flat_mat(name, col, rough=0.6, emit=0.0, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(col); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if emit: b.inputs["Emission Color"].default_value = lin(col); b.inputs["Emission Strength"].default_value = emit
    return m


def image_mat(name, png, rough=0.55, emit=0.0, alpha=False, coat=0.0, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = _img(png); t.interpolation = "Cubic"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    if emit: nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    if alpha: nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if bump:
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(t.outputs["Color"], bw.inputs[0]); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.002; nt.links.new(bw.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def plane(name, w, h, mat, loc=(0, 0, 0), rot=(0, 0, 0)):
    """a w x h plane facing -Y (its front toward a camera at -Y), UV 0..1"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); o.location = loc; o.rotation_euler = rot; return o


# ============================================================== ground + hills
def ground(name, size, res, hf, mat, attrs=None, center=(0, 0)):
    """height-field ground: size (sx, sy) metres, res (nx, ny) quads, hf(x, y) -> z; attrs {name: fn(x, y) -> 0..1}"""
    sx, sy = size; nx, ny = res; cx, cy = center
    vs = []; fs = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = cx - sx / 2 + sx * i / nx; y = cy - sy / 2 + sy * j / ny; vs.append((x, y, hf(x, y)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.shade_smooth()
    for k, fn in (attrs or {}).items():
        at = me.attributes.new(k, "FLOAT", "POINT"); at.data.foreach_set("value", [fn(v[0], v[1]) for v in vs])
    me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); return o


def fbm(x, y, s=0.05, oct=4, seed=0.0):
    v = 0.0; a = 1.0; f = s; n = 0.0
    for _ in range(oct):
        v += a * noise.noise(Vector((x * f + seed, y * f - seed, seed * 0.3))); n += a; a *= 0.5; f *= 2.1
    return v / n


def hill_ring(name, cx, cy, r0, r1, hmax, mat, seed=1.0, seg=(160, 24), base=-0.5, gaps=None):
    """distant rolling hills: a ring from r0 to r1, rising with distance (+ ridges), so the horizon is never flat"""
    na, nr = seg; vs = []; fs = []
    for j in range(nr + 1):
        t = j / nr; r = r0 + (r1 - r0) * t
        for i in range(na):
            a = 2 * math.pi * i / na; x = cx + r * math.cos(a); y = cy + r * math.sin(a)
            ridge = 0.55 + 0.45 * fbm(x, y, 0.004, 4, seed) + 0.35 * abs(fbm(x, y, 0.011, 3, seed + 3))
            g = 1.0 if not gaps else gaps(a)
            vs.append((x, y, base + hmax * (t ** 1.4) * max(0.0, ridge) * g))
    for j in range(nr):
        for i in range(na):
            a = j * na + i; b = j * na + (i + 1) % na; fs.append((a, b, b + na, a + na))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


# ============================================================== asset kits (Poly Haven models)
_KITS = {}


def kit(aid, height=None, keep=None):
    """load a glTF asset once: each mesh's transform baked in, centred on x/y and sat on z = 0. -> [mesh data]"""
    key = (aid, height)
    if key in _KITS: return _KITS[key]
    paths = glob.glob(os.path.join(A, aid, "*.gltf")) + glob.glob(os.path.join(A, aid, "*.glb"))
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=paths[0])
    new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    meshes = []
    for o in new:
        if o.type != "MESH" or len(o.data.vertices) < 12: continue
        if keep and not keep(o): continue
        me = o.data.copy(); me.name = "kit_" + o.name; me.transform(o.matrix_world); meshes.append(me)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    _KITS[key] = meshes
    return meshes


def kit_norm(meshes, height=None, each=True):
    """sit every mesh (each=True: each one is its own variant) on z = 0, centred; scale to height"""
    groups = [[m] for m in meshes] if each else [meshes]
    for g in groups:
        vs = [v.co for m in g for v in m.vertices]
        z0 = min(v.z for v in vs); z1 = max(v.z for v in vs); cx = sum(v.x for v in vs) / len(vs); cy = sum(v.y for v in vs) / len(vs)
        k = height / (z1 - z0) if height else 1.0
        for m in g:
            for v in m.vertices: v.co = Vector(((v.co.x - cx) * k, (v.co.y - cy) * k, (v.co.z - z0) * k))
    return meshes


def put(me, loc, rot_z=0.0, s=1.0, name=None, shadow=True):
    o = link(bpy.data.objects.new(name or me.name, me)); o.location = loc; o.rotation_euler = (0, 0, rot_z)
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.visible_shadow = shadow; return o


def asset(aid, loc, rot_z=0.0, height=None, scale=None):
    """one placed Poly Haven model (all its meshes), sat on the ground at loc"""
    root = P._root(aid.split("/")[-1], loc, rot_z)
    mn, mx = P._asset_bounds(aid)
    s = scale or (height / (mx.z - mn.z) if height else 1.0)
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    P.place_asset(aid, root, (-cx * s, -cy * s, -mn.z * s), (0, 0, 0), s)
    return root


_GRASS = {}


def grass_kit(tint_root="#3a4020", tint_mid="#7a7a3a", tint_tip="#d8c47a", glow=0.0):
    """Poly Haven grass_medium_01 / grass_bermuda_01 clumps with their real blade cut-outs, coloured root->tip"""
    key = (tint_root, tint_mid, tint_tip)
    if key in _GRASS: return _GRASS[key]
    m = bpy.data.materials.new("grass"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    bs = N["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.7; bs.inputs["Subsurface Weight"].default_value = 0.0
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Generated"], sx.inputs[0])
    ramp = N.new("ShaderNodeValToRGB"); ce = ramp.color_ramp.elements
    ce[0].position = 0.0; ce[0].color = lin(tint_root); ce[1].position = 1.0; ce[1].color = lin(tint_tip); e = ce.new(0.45); e.color = lin(tint_mid)
    Lk(sx.outputs["Z"], ramp.inputs["Fac"])
    gd = os.path.join(A, "grass_medium_01", "textures")
    ti = N.new("ShaderNodeTexImage"); ti.image = _img(glob.glob(os.path.join(gd, "*diff*"))[0]); uv = N.new("ShaderNodeUVMap"); Lk(uv.outputs["UV"], ti.inputs["Vector"])
    bw = N.new("ShaderNodeRGBToBW"); Lk(ti.outputs["Color"], bw.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.05; mr.inputs["From Max"].default_value = 0.45
    mr.inputs["To Min"].default_value = 0.7; mr.inputs["To Max"].default_value = 1.2; Lk(bw.outputs[0], mr.inputs["Value"])
    mu = N.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs["Factor"].default_value = 1.0
    Lk(ramp.outputs["Color"], mu.inputs["A"]); Lk(mr.outputs["Result"], mu.inputs["B"]); Lk(mu.outputs["Result"], bs.inputs["Base Color"])
    al = glob.glob(os.path.join(gd, "*alpha*"))
    if al:
        ta = N.new("ShaderNodeTexImage"); ta.image = _img(al[0], True); Lk(uv.outputs["UV"], ta.inputs["Vector"]); Lk(ta.outputs["Color"], bs.inputs["Alpha"])
    if glow:
        Lk(mu.outputs["Result"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = glow
    bs.inputs["Transmission Weight"].default_value = 0.0
    out = {}
    for d, k in (("grass_medium_01", "tall"), ("grass_bermuda_01", "low")):
        ms = kit_norm([mm.copy() for mm in kit(d)])
        for mm in ms: mm.materials.clear(); mm.materials.append(m)
        out[k] = ms
    _GRASS[key] = out
    return out


def grass_scatter(n, region, gz, tint=("#3a4020", "#7a7a3a", "#d8c47a"), h=(0.35, 0.7), seed=5, low=1, shadow=True, glow=0.0, wide=0.6):
    """n tall clumps (+ low tufts) at points region(rng) -> (x, y) or None"""
    G = grass_kit(*tint, glow=glow); rng = random.Random(seed); k = 0; tries = 0
    while k < n and tries < n * 20:
        tries += 1; p = region(rng)
        if p is None: continue
        x, y = p; me = rng.choice(G["tall"]); ht = max(0.1, max(v.co.z for v in me.vertices))
        s = rng.uniform(*h) / ht; o = put(me, (x, y, gz(x, y) - 0.02), rng.uniform(0, 6.28), (s * wide, s * wide, s), "gt", shadow)
        for _ in range(low):
            a = rng.uniform(0, 6.28); r = rng.uniform(0.1, 0.6)
            put(rng.choice(G["low"]), (x + r * math.cos(a), y + r * math.sin(a), gz(x, y) - 0.02), rng.uniform(0, 6.28), rng.uniform(1.4, 2.4), "gl", shadow)
        k += 1


def scatter_kit(aid, n, region, gz, hrange, seed=1, rot=True, shadow=True, tint=None):
    ms = kit_norm([m.copy() for m in kit(aid)], each=False)
    if tint:
        for mm in ms:
            for i, mt in enumerate(mm.materials):
                if mt is None: continue
                c = mt.copy(); nt = c.node_tree; b = next((nn for nn in nt.nodes if nn.type == "BSDF_PRINCIPLED"), None)
                if b and b.inputs["Base Color"].is_linked:
                    src = b.inputs["Base Color"].links[0].from_socket; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
                    mx.inputs["Factor"].default_value = 1.0; nt.links.new(src, [x for x in mx.inputs if x.identifier == "A_Color"][0]); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = lin(tint); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
                mm.materials[i] = c
    ht = max(v.co.z for m in ms for v in m.vertices)
    rng = random.Random(seed); out = []; tries = 0
    while len(out) < n and tries < n * 30:
        tries += 1; p = region(rng)
        if p is None: continue
        s = rng.uniform(*hrange) / ht; rz = rng.uniform(0, 6.28) if rot else 0
        par = empty(aid.split("/")[-1], (p[0], p[1], gz(p[0], p[1]) - 0.03)); par.rotation_euler = (0, 0, rz); par.scale = (s, s, s)
        for mm in ms:
            o = put(mm, (0, 0, 0), 0, 1.0, aid, shadow); o.parent = par
        out.append(par)
    return out


def trees(n, region, gz, h=(6, 9), seed=2, leaf="#7a9a5a", dead=0):
    """Poly Haven island_tree_02: real trunk + leaf cards (cut-out alpha from the leaf map's brightness)"""
    ms = kit_norm([m.copy() for m in kit("island_tree_02")], each=False)
    for mm in ms:
        for i, mt in enumerate(mm.materials):
            if mt is None: continue
            c = mt.copy(); mm.materials[i] = c; nt = c.node_tree; Nn = nt.nodes
            bs = next((x for x in Nn if x.type == "BSDF_PRINCIPLED"), None); tex = next((x for x in Nn if x.type == "TEX_IMAGE" and x.image and "diff" in x.image.name.lower()), None)
            if not bs or not tex: continue
            dim = Nn.new("ShaderNodeMix"); dim.data_type = "RGBA"; dim.blend_type = "MULTIPLY"; dim.inputs["Factor"].default_value = 1.0
            nt.links.new(tex.outputs["Color"], dim.inputs["A"]); nt.links.new(dim.outputs["Result"], bs.inputs["Base Color"])
            if "lea" in c.name.lower():
                dim.inputs["B"].default_value = lin(leaf)
                bw = Nn.new("ShaderNodeRGBToBW"); nt.links.new(tex.outputs["Color"], bw.inputs[0])
                mr = Nn.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.025; mr.inputs["From Max"].default_value = 0.07
                nt.links.new(bw.outputs[0], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], bs.inputs["Alpha"])
            else:
                dim.inputs["B"].default_value = (0.7, 0.66, 0.62, 1)
    ht = max(v.co.z for m in ms for v in m.vertices); rng = random.Random(seed); out = []; tries = 0
    while len(out) < n and tries < n * 30:
        tries += 1; p = region(rng)
        if p is None: continue
        s = rng.uniform(*h) / ht; par = empty("tree", (p[0], p[1], gz(p[0], p[1]) - 0.1)); par.rotation_euler = (0, 0, rng.uniform(0, 6.28)); par.scale = (s, s, s)
        for mm in ms: put(mm, (0, 0, 0), 0, 1.0, "tree").parent = par
        out.append(par)
    return out


# ============================================================== wood structures
def M_post(): return P.tex_mat("post_bark", "pine_bark", "#6a5040", contrast=0.7, size=0.6, rough=0.9, bump=0.5, nmap=0.8, mottle=0.3)
def M_rail(c="#8a6a4a"): return P.tex_mat("rail_" + c, "rough_wood", c, contrast=0.85, size=0.9, rough=0.85, bump=0.4, nmap=0.7, mottle=0.35)
def M_plank(c="#8a6c50", name=None): return P.tex_mat(name or ("plank_" + c), "weathered_planks", c, contrast=0.8, size=1.2, rough=0.85, bump=0.35, nmap=0.7, mottle=0.3)
def M_siding(c): return P.tex_mat("siding_" + c, "weathered_plank_siding", c, contrast=0.75, size=1.5, rough=0.85, bump=0.3, nmap=0.8, mottle=0.3)


def fence(pts, gz, closed=False, post_h=1.55, rails=(0.45, 0.9, 1.35), seed=1, rail_col="#8a6a4a", name="fence", skip=()):
    """split-rail ranch fence: round bark posts at every point, three rough split rails post to post, a little sag and
    twist in every rail, posts leaning a degree or two"""
    rng = random.Random(seed); root = P._root(name, (0, 0, 0)); mbp, mbr = P.MB(), P.MB()
    n = len(pts); segs = n if closed else n - 1
    for i, (x, y) in enumerate(pts):
        z = gz(x, y); lean = Vector((rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), 1)).normalized()
        r = rng.uniform(0.075, 0.095)
        P.tube(mbp, (x, y, z - 0.25), Vector((x, y, z - 0.25)) + lean * (post_h + 0.25 + rng.uniform(-0.06, 0.08)), r, segs=10,
               rfn=lambda t, a=rng.uniform(0, 9): 1.0 + 0.08 * math.sin(t * 7 + a), nlen=6)
    for i in range(segs):
        if i in skip: continue
        a = Vector((*pts[i], 0)); b = Vector((*pts[(i + 1) % n], 0)); a.z = gz(a.x, a.y); b.z = gz(b.x, b.y)
        d = (b - a); L_ = d.length; d.normalize(); side = Vector((-d.y, d.x, 0))
        for k, hgt in enumerate(rails):
            sag = rng.uniform(0.01, 0.05); off = side * rng.uniform(-0.05, 0.05)
            pa = a + Vector((0, 0, hgt + rng.uniform(-0.04, 0.04))) - d * 0.12 + off; pb = b + Vector((0, 0, hgt + rng.uniform(-0.04, 0.04))) + d * 0.12 + off
            mid = (pa + pb) / 2 - Vector((0, 0, sag))
            yaw = math.atan2(d.y, d.x); M = Matrix.Translation(mid) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(math.atan2(pb.z - pa.z, L_), 4, "Y").inverted() @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, "X")
            P.box(mbr, (0, 0, 0), (L_ + 0.24, rng.uniform(0.1, 0.14), rng.uniform(0.07, 0.1)), M=M, bevel=0.02, bsegs=2, grain=0, mi=0, mi_end=1,
                  jitter=0.008, seed=i * 7 + k, uvoff=(rng.uniform(0, 5), rng.uniform(0, 5)), ring_r=0.06, pith=(0, 0))
    mbp.build(name + "_posts", [M_post(), P.endgrain_mat("post_end")], root, sharp=0)
    mbr.build(name + "_rails", [M_rail(rail_col), P.endgrain_mat("rail_end")], root, sharp=40)
    return root


def gate(loc, width=3.6, open_ang=0.0, gz=lambda x, y: 0.0, seed=4, name="gate", fall=0.0):
    """ranch gate: two heavy posts, a plank gate (5 boards + Z brace) hinged on the left post, swung open by open_ang"""
    x0, y0 = loc; root = P._root(name, (x0, y0, gz(x0, y0))); mb = P.MB(); rng = random.Random(seed)
    for sx in (-width / 2, width / 2):
        P.tube(mb, (sx, 0, -0.3), (sx, 0, 1.95), 0.12, segs=12, nlen=4)
    mb.build(name + "_posts", [M_post()], root, sharp=0)
    g = P._root(name + "_leaf", (-width / 2 + 0.14, 0, 0), parent=root); g.rotation_euler = (-fall, 0, open_ang)   # r3c: fall = kicked off its hinges, tipping over toward +y
    mg = P.MB(); gw = width - 0.3
    for k in range(5):
        P.box(mg, (gw / 2, 0, 0.3 + k * 0.28), (gw, 0.045, 0.16), bevel=0.01, grain=0, mi=0, mi_end=1, jitter=0.004, seed=k, uvoff=(rng.uniform(0, 4), 0))
    for xx in (0.06, gw - 0.06, gw / 2):
        P.box(mg, (xx, 0.05, 0.86), (0.13, 0.05, 1.3), bevel=0.01, grain=2, mi=0, mi_end=1)
    dl = math.hypot(gw - 0.2, 1.0); ang = math.atan2(1.0, gw - 0.2)
    P.box(mg, (0, 0, 0), (dl, 0.05, 0.13), M=Matrix.Translation((gw / 2, -0.05, 0.86)) @ Matrix.Rotation(-ang, 4, "Y"), bevel=0.01, grain=0, mi=0, mi_end=1)
    mg.build(name + "_boards", [M_plank("#9a7a58", "gate_wood"), P.endgrain_mat("gate_end")], g, sharp=40)
    mi = P.MB()
    for zz in (0.42, 1.3):
        P.box(mi, (0.16, -0.035, zz), (0.42, 0.012, 0.06), bevel=0.004)
    mi.build(name + "_hinge", [P.iron_mat("gate_iron", rust_amt=0.5)], g, sharp=30)
    return root


def _wheel(wood, iron, c, R, seed): P._wheel_into(wood, iron, Vector(c), R, spokes=12, width=0.08, seed=seed)


def wagon(loc, rot_z=0.0, tip=0.0, load=0.0, name="wagon", color="#6a4a32", paint="#7a3a2a"):
    """1860s freight wagon: high box bed with plank sides and iron straps, big rear wheels (R 0.68), smaller front (R 0.52),
    tongue pole, driver bench. Front = +X. tip (rad) tilts the bed backward about the rear axle (dumping out the
    tailgate, which is left off). load: salt level 0..1 inside the bed. -> (root, bed_root, tail point world)"""
    root = P._root(name, loc, rot_z)
    wood, iron = P.MB(), P.MB()
    Rr, Rf, track, xr, xf = 0.68, 0.52, 1.5, -1.05, 1.15
    for sy in (-1, 1):
        _wheel(wood, iron, (xr, sy * track / 2, Rr), Rr, 0.1 * sy); _wheel(wood, iron, (xf, sy * track / 2, Rf), Rf, 0.2 * sy)
    P.tube(wood, (xr, -track / 2 - 0.1, Rr), (xr, track / 2 + 0.1, Rr), 0.05, segs=10)
    P.tube(wood, (xf, -track / 2 - 0.1, Rf), (xf, track / 2 + 0.1, Rf), 0.045, segs=10)
    P.box(wood, ((xr + xf) / 2, 0, Rf + 0.12), (xf - xr + 0.3, 0.12, 0.1), bevel=0.012, grain=0, mi=0, mi_end=1)   # reach pole
    P.box(wood, (xf, 0, Rf + 0.08), (0.18, track - 0.1, 0.12), bevel=0.012, grain=1, mi=0, mi_end=1)   # front bolster
    P.box(wood, (xr, 0, Rr + 0.06), (0.18, track - 0.1, 0.12), bevel=0.012, grain=1, mi=0, mi_end=1)
    P.sweep(wood, [(xf + 0.1, 0, Rf + 0.02), (xf + 1.2, 0, 0.45), (xf + 2.9, 0, 0.12)], 0.05, segs=8)   # tongue resting toward the ground
    P.box(wood, (xf + 2.9, 0, 0.1), (0.08, 0.9, 0.08), bevel=0.01, grain=1, mi=0, mi_end=1)
    wood.build(name + "_gear", [P.M_wood("wagon_gear", "#5a4030", tex="weathered_planks", size=0.8, contrast=0.8, mottle=0.3), P.endgrain_mat("wagon_end")], root, sharp=40)
    iron.build(name + "_iron", [P.iron_mat("wagon_iron", rust_amt=0.4)], root, sharp=40)
    # the bed, pivoting on the rear axle
    bed = P._root(name + "_bed", (xr - 0.35, 0, Rr + 0.2), parent=root); bed.rotation_euler.y = tip
    b = P.MB(); bi = P.MB(); L_, W_, Hs = 3.3, 1.25, 0.62; x0 = 0.0   # bed local: rear edge at x = 0, runs to +x
    for k in range(int(L_ / 0.18)):
        P.box(b, (x0 + 0.09 + k * 0.18 * L_ / (int(L_ / 0.18) * 0.18), 0, 0.03), (0.17, W_, 0.05), bevel=0.004, grain=1, mi=0, mi_end=1, jitter=0.002, seed=k)
    rng = random.Random(7)
    for sy in (-1, 1):
        for k in range(3):
            P.box(b, (L_ / 2, sy * W_ / 2, 0.14 + k * 0.2), (L_, 0.04, 0.18), bevel=0.006, grain=0, mi=2, mi_end=1, jitter=0.003, seed=k + sy * 9, uvoff=(rng.uniform(0, 4), rng.uniform(0, 4)))
        for xx in (0.05, L_ * 0.33, L_ * 0.66, L_ - 0.05):
            P.box(b, (xx, sy * (W_ / 2 + 0.03), Hs / 2 + 0.02), (0.06, 0.04, Hs + 0.06), bevel=0.008, grain=2, mi=0, mi_end=1)
            P.box(bi, (xx, sy * (W_ / 2 + 0.055), Hs / 2 + 0.02), (0.075, 0.01, Hs + 0.02), bevel=0.003)
    for k in range(3):   # front board
        P.box(b, (L_, 0, 0.14 + k * 0.2), (0.04, W_, 0.18), bevel=0.006, grain=1, mi=2, mi_end=1)
    P.box(b, (L_ + 0.35, 0, Hs + 0.25), (0.32, W_ + 0.1, 0.06), bevel=0.01, grain=1, mi=0, mi_end=1)   # driver bench
    for sy in (-1, 1): P.box(b, (L_ + 0.35, sy * 0.5, Hs - 0.02), (0.06, 0.06, 0.5), bevel=0.006, grain=2, mi=0, mi_end=1)
    b.build(name + "_box", [P.M_wood("wagon_floor", "#7a5a40", tex="weathered_planks", size=1.0), P.endgrain_mat("wagon_end"),
                            P.M_wood("wagon_side_" + paint, paint, tex="weathered_planks", size=1.0, contrast=0.9, mottle=0.4)], bed, sharp=40)
    bi.build(name + "_straps", [P.iron_mat("wagon_iron", rust_amt=0.4)], bed, sharp=30)
    if load > 0:
        salt_pile((L_ * 0.5, 0, 0.06), (L_ * 0.48, W_ * 0.47), Hs * load, seed=3, parent=bed, name=name + "_load", box=True)
    bpy.context.view_layer.update()
    tail = bed.matrix_world @ Vector((0, 0, 0.05))
    return root, bed, tail


def tip_cart(loc, rot_z=0.0, tip=0.0, load=0.0, name="cart", paint="#8a3a28"):
    """two-wheel tip cart (the period dump cart): one pair of big spoked wheels (R 0.78) on one axle, a deep plank box
    balanced over the axle that tips backward on it to dump out of the open tail, two shafts forward resting on a prop.
    Front = +X. tip (rad): the box tilts back about the axle. load: salt level 0..1. -> (root, bed_root, tail point world)"""
    root = P._root(name, loc, rot_z)
    R, track = 0.78, 1.62
    wood, iron = P.MB(), P.MB()
    for sy in (-1, 1): P._wheel_into(wood, iron, Vector((0, sy * track / 2, R)), R, spokes=12, width=0.09, seed=0.13 * sy)
    P.tube(wood, (0, -track / 2 - 0.12, R), (0, track / 2 + 0.12, R), 0.055, segs=12)
    # chassis: two side beams from the axle forward into the shafts, cross bars, a prop leg under the shaft ends
    zb = R + 0.12
    for sy in (-1, 1):
        y = sy * 0.62
        P.sweep(wood, [(-0.45, y, zb), (1.1, y, zb), (1.5, y * 0.92, zb - 0.06), (3.1, y * 0.85, zb - 0.32)], 0.05, square=True)
        P.box(wood, (0.0, y, (R + zb) / 2), (0.16, 0.08, zb - R + 0.08), bevel=0.01, grain=2, mi=0, mi_end=1)
    for xx in (-0.35, 0.55, 1.1): P.box(wood, (xx, 0, zb), (0.1, 1.3, 0.09), bevel=0.01, grain=1, mi=0, mi_end=1)
    P.box(wood, (3.0, 0, zb - 0.32), (0.08, 1.15, 0.07), bevel=0.01, grain=1, mi=0, mi_end=1)
    for sy in (-1, 1): P.tube(wood, (2.85, sy * 0.5, zb - 0.3), (2.95, sy * 0.48, 0.0), 0.04, segs=8)
    wood.build(name + "_gear", [P.M_wood("cart_gear", "#5a4030", tex="weathered_planks", size=0.8, contrast=0.8, mottle=0.3), P.endgrain_mat("cart_end")], root, sharp=40)
    iron.build(name + "_iron", [P.iron_mat("cart_iron", rust_amt=0.4)], root, sharp=40)
    # the box: pivots on the axle line; floor from x = -1.25 (open tail) to +1.15 (front board)
    bed = P._root(name + "_bed", (0, 0, zb + 0.06), parent=root); bed.rotation_euler.y = tip
    b, bi = P.MB(), P.MB(); x0, x1, W_, Hs = -1.25, 1.15, 1.42, 0.68
    n = 13
    for k in range(n):
        P.box(b, (x0 + (k + 0.5) * (x1 - x0) / n, 0, 0.03), ((x1 - x0) / n - 0.008, W_, 0.05), bevel=0.004, grain=1, mi=0, mi_end=1, jitter=0.002, seed=k)
    rng = random.Random(7)
    for sy in (-1, 1):
        for k in range(3):
            P.box(b, ((x0 + x1) / 2, sy * W_ / 2, 0.15 + k * 0.215), (x1 - x0, 0.045, 0.2), bevel=0.006, grain=0, mi=2, mi_end=1, jitter=0.003, seed=k + sy * 9,
                  uvoff=(rng.uniform(0, 4), rng.uniform(0, 4)))
        for xx in (x0 + 0.04, (x0 + x1) / 2, x1 - 0.04):
            P.box(b, (xx, sy * (W_ / 2 + 0.035), Hs / 2 + 0.03), (0.07, 0.04, Hs + 0.06), bevel=0.008, grain=2, mi=0, mi_end=1)
            P.box(bi, (xx, sy * (W_ / 2 + 0.06), Hs / 2 + 0.03), (0.085, 0.01, Hs + 0.02), bevel=0.003)
        P.box(b, ((x0 + x1) / 2, sy * (W_ / 2 + 0.01), Hs + 0.06), (x1 - x0 + 0.1, 0.09, 0.06), bevel=0.01, grain=0, mi=0, mi_end=1)
    for k in range(3):
        P.box(b, (x1, 0, 0.15 + k * 0.215), (0.045, W_, 0.2), bevel=0.006, grain=1, mi=2, mi_end=1)
    b.build(name + "_box", [P.M_wood("cart_floor", "#7a5a40", tex="weathered_planks", size=1.0), P.endgrain_mat("cart_end"),
                            P.M_wood("cart_side_" + paint, paint, tex="weathered_planks", size=1.0, contrast=0.9, mottle=0.4)], bed, sharp=40)
    bi.build(name + "_straps", [P.iron_mat("cart_iron", rust_amt=0.4)], bed, sharp=30)
    if load > 0:
        salt_pile(((x0 + x1) / 2 + 0.25, 0, 0.06), ((x1 - x0) * 0.4, W_ * 0.47), Hs * load, seed=3, parent=bed, name=name + "_load", box=True)
    bpy.context.view_layer.update()
    tail = bed.matrix_world @ Vector((x0, 0, 0.05))
    return root, bed, tail


def wheelbarrow(loc, rot_z=0.0, roll=0.0, load=0.0, name="barrow", paint="#a8442c", scale=1.0):
    """a wooden farm wheelbarrow: a flared plank tray with iron corner straps, one spoked iron-tyred wheel at the front,
    two long handles, two legs. roll (deg): the whole barrow goes over sideways toward its local -Y, pivoting on that
    side's ground line (a mid-fall dump). load: salt heaped in the tray. -> (root, tray, tail world point, pour dir)"""
    R = 0.24; wx = 0.95
    root = P._root(name, loc, rot_z); root.scale = (scale, scale, scale)
    pitch = P._root(name + "_pitch", (wx, 0, R), parent=root)          # r3 anim: handles lifted while pushed (rot y about the axle)
    unp = P._root(name + "_unpitch", (-wx, 0, -R), parent=pitch)
    pv = P._root(name + "_pivot", (0, -0.46, 0), parent=unp); pv.rotation_euler.x = math.radians(roll)
    body = P._root(name + "_body", (0, 0.46, 0), parent=pv)
    wood, iron = P.MB(), P.MB(); ww, wi = P.MB(), P.MB()
    P._wheel_into(ww, wi, Vector((0, 0, 0)), R, spokes=8, width=0.07, seed=0.3)   # own object at the axle so it can spin (rot y)
    P.tube(iron, (wx, -0.09, R), (wx, 0.09, R), 0.025, segs=10)
    for sy in (-1, 1):   # handles: from the axle fork back under the tray, rising to the grips
        P.sweep(wood, [(wx, sy * 0.09, R), (0.55, sy * 0.2, 0.36), (-0.55, sy * 0.3, 0.42), (-1.45, sy * 0.36, 0.66)], 0.035, square=True)
        P.box(wood, (-0.42, sy * 0.28, 0.21), (0.07, 0.06, 0.42), bevel=0.008, grain=2, mi=0, mi_end=1)   # legs
        P.sweep(iron, [(-0.42, sy * 0.28, 0.06), (-0.2, sy * 0.25, 0.36)], 0.012, segs=6)   # leg brace
        P.tube(wood, (-1.45, sy * 0.36, 0.66), (-1.62, sy * 0.37, 0.7), 0.042, segs=10)    # grip
    wood.build(name + "_frame", [P.M_wood("barrow_frame", "#6a4a32", tex="weathered_planks", size=0.6, contrast=0.8, mottle=0.3), P.endgrain_mat("barrow_end")], body, sharp=40)
    iron.build(name + "_iron", [P.iron_mat("barrow_iron", rust_amt=0.45)], body, sharp=40)
    wh = P._root(name + "_wheel", (wx, 0, R), parent=body)
    ww.build(name + "_wheelw", [P.M_wood("barrow_frame", "#6a4a32", tex="weathered_planks", size=0.6, contrast=0.8, mottle=0.3), P.endgrain_mat("barrow_end")], wh, sharp=40)
    wi.build(name + "_wheeli", [P.iron_mat("barrow_iron", rust_amt=0.45)], wh, sharp=40)
    tray = P._root(name + "_tray", (0, 0, 0.44), parent=body)
    b, bi = P.MB(), P.MB(); x0, x1, W_ = -0.6, 0.5, 0.62
    for k in range(5): P.box(b, (x0 + (k + 0.5) * (x1 - x0) / 5, 0, 0.0), ((x1 - x0) / 5 - 0.006, W_, 0.04), bevel=0.004, grain=1, mi=0, mi_end=1, jitter=0.002, seed=k)
    for sy in (-1, 1):
        Ms = Matrix.Translation((0, sy * (W_ / 2 + 0.06), 0.2)) @ Matrix.Rotation(sy * -0.32, 4, "X")
        for k in range(2): P.box(b, ((x0 + x1) / 2 + 0.05, 0, -0.08 + k * 0.19), (x1 - x0 + 0.25, 0.035, 0.18), M=Ms, bevel=0.005, grain=0, mi=2, mi_end=1, seed=k + 5 * sy)
        P.box(b, ((x0 + x1) / 2 + 0.05, 0, 0.2), (x1 - x0 + 0.3, 0.06, 0.05), M=Ms, bevel=0.008, grain=0, mi=0, mi_end=1)   # rim rail
        for xx in (x0 + 0.02, x1 + 0.05): P.box(bi, (xx, 0, 0.05), (0.06, 0.045, 0.34), M=Ms, bevel=0.003)
    Mf = Matrix.Translation((x1 + 0.12, 0, 0.2)) @ Matrix.Rotation(-0.55, 4, "Y")
    for k in range(2): P.box(b, (0, 0, -0.08 + k * 0.19), (0.035, W_ + 0.24, 0.18), M=Mf, bevel=0.005, grain=1, mi=2, mi_end=1)
    P.box(b, (x0 - 0.02, 0, 0.16), (0.035, W_ + 0.1, 0.32), bevel=0.005, grain=1, mi=2, mi_end=1)
    b.build(name + "_trayw", [P.M_wood("barrow_floor", "#7a5a40", tex="weathered_planks", size=0.8), P.endgrain_mat("barrow_end"),
                              P.M_wood("barrow_side_" + paint, paint, tex="weathered_planks", size=0.8, contrast=0.9, mottle=0.45)], tray, sharp=40)
    bi.build(name + "_straps", [P.iron_mat("barrow_iron", rust_amt=0.45)], tray, sharp=30)
    for o in (o for o in bpy.data.objects if o.name.startswith(name + "_") and o.type == "MESH"): TC.add_ink(o, 0.008)
    if load > 0:
        salt_pile(((x0 + x1) / 2, 0, 0.03), ((x1 - x0) * 0.5, W_ * 0.56), 0.46 * load, seed=5, parent=tray, name=name + "_load", box=True)
    bpy.context.view_layer.update()
    tail = tray.matrix_world @ Vector(((x0 + x1) / 2, -(W_ / 2 + 0.14), 0.36))
    pour = (root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    return root, tray, tail, pour


def salt_mat():
    m = bpy.data.materials.get("salt")
    if m: return m
    m = bpy.data.materials.new("salt"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin("#d2c9bb"); b.inputs["Roughness"].default_value = 0.7; b.inputs["Coat Weight"].default_value = 0.04
    b.inputs["Subsurface Weight"].default_value = 0.12; b.inputs["Subsurface Radius"].default_value = (0.02, 0.02, 0.025); b.inputs["Specular IOR Level"].default_value = 0.6
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 70; L(tc.outputs["Object"], vo.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; L(tc.outputs["Object"], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.006; L(vo.outputs["Distance"], bp.inputs["Height"])   # r3: coarse crystals, not plastic; L(bp.outputs[0], b.inputs["Normal"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; [x for x in mx.inputs if x.identifier == "A_Color"][0].default_value = lin("#a89e90"); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = lin("#e4ddd0"); L(vo.outputs["Distance"], mx.inputs["Factor"])
    L(mx.outputs[2], b.inputs["Base Color"])
    return m


def salt_pile(c, r, h, seed=1, parent=None, name="salt", box=False, res=64):
    """a heap of coarse salt: a soft cone with slumps and lumps (box=True: a flat-topped load filling a rectangle r=(rx, ry))"""
    rng = random.Random(seed); bm = bmesh.new()
    vs = []
    for j in range(res + 1):
        row = []
        for i in range(res + 1):
            u = -1 + 2 * i / res; v = -1 + 2 * j / res
            if box:
                rx, ry = r; x, y = u * rx, v * ry
                e = max(abs(u), abs(v)); dm = math.sqrt(u * u * 0.6 + v * v)   # r3: a heaped dome of salt, lumpy, not a flat slab
                z = h * max(0.0, 1 - min(1.0, dm) ** 1.8) * (1 - max(0, (e - 0.9) / 0.1) ** 2) * (0.94 + 0.06 * noise.noise(Vector((x * 4 + seed, y * 4, 0))))
                z += 0.012 * (noise.noise(Vector((x * 22, y * 22, seed))) + 0.5) + h * 0.12
            else:
                x, y = u * r * 1.6, v * r * 1.6; d = math.hypot(x, y) / r
                d = d * (1 + 0.12 * noise.noise(Vector((x * 0.9 + seed, y * 0.9, 1.0))))
                z = h * max(0.0, 1 - d) ** 1.15 if d < 1 else 0.0
                z = z * (1 + 0.1 * noise.noise(Vector((x * 2.5, y * 2.5 + seed, 2)))) + (0.015 * (noise.noise(Vector((x * 18, y * 18, seed))) + 0.5) if z > 0.004 else -0.01)
            row.append(bm.verts.new((c[0] + x, c[1] + y, c[2] + z)))
        vs.append(row)
    for j in range(res):
        for i in range(res): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(salt_mat())
    o = link(bpy.data.objects.new(name, me))
    if parent: o.parent = parent
    return o


def grains(name, pts_fn, n, r=(0.008, 0.02), seed=2, mat=None):
    """many small chunks (salt pouring, sparks, droplets): pts_fn(rng) -> (x, y, z)"""
    rng = random.Random(seed)
    cs = [tuple(pts_fn(rng)) for _ in range(n)]
    me = chunk_mesh(name, cs, [rng.uniform(*r) for _ in range(n)], [rng.uniform(0.7, 1.3) for _ in range(n)]); me.materials.append(mat or salt_mat())
    return link(bpy.data.objects.new(name, me))


def bucket(loc, rot_z=0.0, height=0.36): return asset("wooden_bucket_01", loc, rot_z, height)


def campfire(loc, gz, scale=1.0, frame=12, cam=None):
    """stone ring + burning logs (props_lib) + a real filmed flame (fire_footage flipbook frame) on two crossed cards,
    a warm key light with a soft radius, and rising sparks"""
    x, y = loc; z = gz(x, y)
    P.fire_ring((x, y, z), radius=0.5 * scale, stones=11, logs=True, stone_size=0.2 * scale)
    fp = os.path.join(A, "fire_footage", "flipbook_v12", "flame_%03d.png" % frame)
    m = bpy.data.materials.new("flame"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; N.remove(N["Principled BSDF"])
    t = N.new("ShaderNodeTexImage"); t.image = _img(fp); t.extension = "CLIP"; t.interpolation = "Cubic"
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 7.0; Lk(t.outputs["Color"], em.inputs["Color"])
    tr = N.new("ShaderNodeBsdfTransparent"); ad = N.new("ShaderNodeAddShader"); Lk(tr.outputs[0], ad.inputs[0]); Lk(em.outputs[0], ad.inputs[1])
    Lk(ad.outputs[0], N["Material Output"].inputs["Surface"])   # additive: black = nothing, flame = light
    im = t.image; ar = im.size[1] / max(1, im.size[0])
    fw = 1.1 * scale
    cards = []
    for k, rz in enumerate((0.0, math.pi / 2)):
        pl = plane("flame%d" % k, fw, fw * ar, m, (x, y, z + fw * ar / 2 + 0.05), (0, 0, rz)); pl.visible_shadow = False; pl.visible_diffuse = False; cards.append(pl)
    if cam is not None:   # turn the front card to the lens
        d = cam.location - Vector((x, y, z)); cards[0].rotation_euler.z = math.atan2(d.y, d.x) - math.pi / 2 + math.pi; cards[1].rotation_euler.z = cards[0].rotation_euler.z + 0.6
    lt = point((x, y, z + 0.55 * scale), 900 * scale, "#ff9a48", radius=0.35 * scale, name="fire_light")
    point((x, y, z + 1.2 * scale), 220 * scale, "#ffb868", radius=0.6, name="fire_fill")
    sm = flat_mat("spark", "#ffb050", emit=12.0)
    grains("sparks", lambda r: (x + r.gauss(0, 0.12) * scale, y + r.gauss(0, 0.12) * scale, z + 1.0 * scale + abs(r.gauss(0, 0.9)) * scale), 40, (0.003, 0.006), 11, sm).visible_shadow = False
    return lt


def water_mat(deep="#1f3c40", shallow="#5a7a6a", rough=0.03, wave=0.35, scale=0.6):
    m = bpy.data.materials.new("water"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(shallow); b.inputs["Roughness"].default_value = rough; b.inputs["IOR"].default_value = 1.333
    b.inputs["Transmission Weight"].default_value = 1.0
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 2.5, 1.0); L(tc.outputs["Object"], mp.inputs["Vector"])
    w1 = N.new("ShaderNodeTexNoise"); w1.inputs["Scale"].default_value = scale; w1.inputs["Detail"].default_value = 8; w1.inputs["Roughness"].default_value = 0.6; L(mp.outputs[0], w1.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = wave; bp.inputs["Distance"].default_value = 0.05; L(w1.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    v = N.new("ShaderNodeVolumeAbsorption"); v.inputs["Color"].default_value = lin(deep); v.inputs["Density"].default_value = 1.4
    sc_ = N.new("ShaderNodeVolumeScatter"); sc_.inputs["Color"].default_value = lin("#6a8a70"); sc_.inputs["Density"].default_value = 0.25
    ad = N.new("ShaderNodeAddShader"); L(v.outputs[0], ad.inputs[0]); L(sc_.outputs[0], ad.inputs[1]); L(ad.outputs[0], N["Material Output"].inputs["Volume"])
    return m


def water_box(name, x0, x1, y0, y1, z_top, depth, mat, res=(120, 40), wav=0.0):
    """a closed water body (surface + volume): top at z_top, small real waves on top (wav metres)"""
    bm = bmesh.new()
    nx, ny = res; top = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny
            z = z_top + wav * (noise.noise(Vector((x * 0.35, y * 0.9, 0.0))) + 0.4 * noise.noise(Vector((x * 1.3, y * 2.2, 3.0))))
            row.append(bm.verts.new((x, y, z)))
        top.append(row)
    for j in range(ny):
        for i in range(nx): bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
    ring = [top[0][i] for i in range(nx + 1)] + [top[j][nx] for j in range(1, ny + 1)] + [top[ny][i] for i in range(nx - 1, -1, -1)] + [top[j][0] for j in range(ny - 1, 0, -1)]
    bot = [bm.verts.new((v.co.x, v.co.y, z_top - depth)) for v in ring]
    for k in range(len(ring)):
        bm.faces.new((ring[(k + 1) % len(ring)], ring[k], bot[k], bot[(k + 1) % len(ring)]))
    bm.faces.new(list(reversed(bot)) if True else bot)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(mat)
    return link(bpy.data.objects.new(name, me))


def splash(c, size=1.0, n=900, seed=5, name="splash", backlit="#fff4dc"):
    """a crown splash: a thin translucent crown sheet (displaced, holes), sprays of droplets thrown up and out, and a puff of
    spray mist that glows when the sun is behind it"""
    rng = random.Random(seed); cx, cy, cz = c
    dm = bpy.data.materials.new(name + "_drop"); dm.use_nodes = True; b = dm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin("#eef6f4"); b.inputs["Roughness"].default_value = 0.05; b.inputs["Transmission Weight"].default_value = 0.85; b.inputs["IOR"].default_value = 1.33
    b.inputs["Emission Color"].default_value = lin(backlit); b.inputs["Emission Strength"].default_value = 0.12
    def drop(r):
        a = r.uniform(0, 6.28); sp = r.uniform(0.3, 1.0); up = r.uniform(0.2, 1.0) ** 0.7
        rr = size * (0.4 + 1.3 * sp * r.uniform(0.6, 1.0)); h = size * 2.6 * up * (1 - 0.6 * sp)
        return (cx + rr * math.cos(a), cy + rr * math.sin(a), cz + h * r.uniform(0.3, 1.0))
    grains(name + "_drops", drop, n, (0.005 * size, 0.018 * size), seed, dm).visible_shadow = False
    # the crown: a flared open cylinder, ragged top
    bm = bmesh.new(); seg = 64; rows = 8; vs = []
    for j in range(rows + 1):
        t = j / rows; row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; rag = 1 + 0.35 * noise.noise(Vector((math.cos(a) * 3 + seed, math.sin(a) * 3, 0))) * t
            r = size * (0.5 + 0.55 * t ** 1.4); z = size * 0.75 * t * rag
            row.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), cz + z)))
        vs.append(row)
    for j in range(rows):
        for i in range(seg): bm.faces.new((vs[j][i], vs[j][(i + 1) % seg], vs[j + 1][(i + 1) % seg], vs[j + 1][i]))
    me = bpy.data.meshes.new(name + "_crown"); bm.to_mesh(me); bm.free(); me.shade_smooth()
    cm = bpy.data.materials.new(name + "_crown"); cm.use_nodes = True; nt = cm.node_tree; N = nt.nodes; Lk = nt.links.new; bb = N["Principled BSDF"]
    bb.inputs["Base Color"].default_value = lin("#f2f8f6"); bb.inputs["Roughness"].default_value = 0.1; bb.inputs["Transmission Weight"].default_value = 0.7
    bb.inputs["Emission Color"].default_value = lin(backlit); bb.inputs["Emission Strength"].default_value = 0.5
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0 / size; nz.inputs["Detail"].default_value = 6; Lk(tc.outputs["Object"], nz.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.55; Lk(nz.outputs["Fac"], mr.inputs["Value"]); Lk(mr.outputs["Result"], bb.inputs["Alpha"])
    me.materials.append(cm); cr = link(bpy.data.objects.new(name + "_crown", me)); cr.visible_shadow = False
    mist((cx, cy, cz + size * 1.0), (size * 3, size * 3, size * 2.2), 0.5, size * 2.2, color="#ffffff", scale=0.9 / size, aniso=0.5, name=name + "_mist")
    return cr


def text_mesh(txt, size, loc, rot, col="#1a1410", extrude=0.004, font="ROCKEB.TTF", emit=0.0):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = txt; cu.size = size; cu.extrude = extrude; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    try: cu.font = bpy.data.fonts.load("C:/Windows/Fonts/" + font, check_existing=True)
    except Exception: pass
    o = link(bpy.data.objects.new("txt", cu)); o.location = loc; o.rotation_euler = rot; o.data.materials.append(flat_mat("txt_" + col, col, 0.5, emit)); return o


# ============================================================== market pieces
def facade(x, y, w, h, color, sign_png=None, seed=1, rot_z=0.0, porch=True, name="shop"):
    """false-front western shop: plank-siding box, a taller square false front with a cornice, a painted sign board,
    two sash windows and a door, a plank porch under a shed awning on posts"""
    root = P._root(name, (x, y, 0), rot_z); rng = random.Random(seed)
    d = 8.0; hf = h + 1.6
    mb = P.MB()
    P.box(mb, (0, d / 2, h / 2), (w, d, h), grain=2, mi=0, mi_end=0)
    P.box(mb, (0, -0.04, hf / 2), (w, 0.16, hf), grain=2, mi=0, mi_end=0)   # false front
    mb.build(name + "_walls", [M_siding(color)], root, sharp=30)
    tr = P.MB()
    P.box(tr, (0, -0.2, hf + 0.08), (w + 0.4, 0.5, 0.16), bevel=0.02, grain=0, mi=0, mi_end=0)   # cornice
    P.box(tr, (0, -0.15, hf - 0.15), (w + 0.2, 0.3, 0.1), bevel=0.01, grain=0, mi=0, mi_end=0)
    for sx in (-w / 2 + 0.08, w / 2 - 0.08): P.box(tr, (sx, -0.14, hf / 2), (0.16, 0.12, hf), bevel=0.01, grain=2, mi=0, mi_end=0)   # corner boards
    wins = (-w * 0.3, w * 0.3)
    for wx in wins:   # sash windows: frame, mullions
        P.box(tr, (wx, -0.12, 1.75), (1.3, 0.08, 0.1), grain=0); P.box(tr, (wx, -0.12, 0.85), (1.4, 0.14, 0.1), grain=0)
        P.box(tr, (wx, -0.12, 3.05), (1.3, 0.08, 0.12), grain=0)
        for sx in (-0.62, 0.62): P.box(tr, (wx + sx, -0.12, 1.95), (0.1, 0.08, 2.3), grain=2)
        P.box(tr, (wx, -0.11, 1.95), (0.05, 0.05, 2.2), grain=2); P.box(tr, (wx, -0.11, 1.95), (1.2, 0.05, 0.05), grain=0)
    P.box(tr, (0, -0.12, 1.3), (1.4, 0.1, 2.6), grain=2)
    tr.build(name + "_trim", [M_plank("#e8dcc4" if rng.random() < 0.5 else "#5a3a2a", name + "_trimm")], root, sharp=30)
    gm = bpy.data.materials.get("window_glass") or flat_mat("window_glass", "#1a1c22", 0.08, coat=1.0)
    gl = P.MB()
    for wx in wins: P.box(gl, (wx, -0.06, 1.95), (1.2, 0.02, 2.2))
    gl.build(name + "_glass", [gm], root)
    dm = P.MB(); P.box(dm, (0, -0.08, 1.25), (1.2, 0.06, 2.5), grain=2, mi=0); dm.build(name + "_door", [M_plank("#4a2c1c", "door_wood")], root, sharp=30)
    if sign_png:
        plane(name + "_sign", w * 0.8, w * 0.8 * 420 / 1800, image_mat(name + "_signm", sign_png, 0.6), (0, -0.14, h + 0.6), (0, 0, 0)).parent = root
    if porch:
        pm = P.MB()
        P.box(pm, (0, -1.4, 0.15), (w + 0.4, 2.9, 0.1), grain=0)
        for sx in (-w / 2, -w / 6, w / 6, w / 2): P.box(pm, (sx, -2.7, 1.55), (0.14, 0.14, 2.9), bevel=0.015, grain=2)
        P.box(pm, (0, -2.7, 3.0), (w + 0.4, 0.16, 0.16), grain=0)
        pm.build(name + "_porch", [M_plank("#7a5c44", "porch_wood")], root, sharp=30)
        rf = P.MB(); M = Matrix.Translation((0, -1.4, 3.35)) @ Matrix.Rotation(math.radians(12), 4, "X")
        P.box(rf, (0, 0, 0), (w + 0.6, 3.2, 0.06), M=M, grain=1, mi=0); rf.build(name + "_awning", [M_plank("#6a5a4a", "roof_wood")], root, sharp=30)
    return root


def platform_scale(loc, needle_v=1000.0, gz=lambda x, y: 0.0):
    """the market's big platform stock scale: a raised plank deck with an iron-strapped frame and a ramp, and at its left end
    a tall beam house carrying the painted dial (0-2000 LBS, red line at 1200), the 'PRICE PER POUND' plate below it, and a
    cross beam over the deck with the hanging 'CATTLE BOUGHT BY WEIGHT' sign. -> anchors"""
    x, y = loc; root = P._root("scale", (x, y, gz(x, y)))
    deck = P.MB(); L_, W_ = 4.4, 2.6
    for k in range(int(L_ / 0.22)):
        P.box(deck, (-L_ / 2 + 0.11 + k * 0.22, 0, 0.3), (0.21, W_, 0.06), bevel=0.006, grain=1, mi=0, mi_end=1, jitter=0.003, seed=k, uvoff=(k * 0.7, 0))
    for sy in (-1, 1): P.box(deck, (0, sy * (W_ / 2 + 0.06), 0.15), (L_ + 0.2, 0.14, 0.32), bevel=0.01, grain=0, mi=0, mi_end=1)
    for sx in (-1, 1): P.box(deck, (sx * (L_ / 2 + 0.05), 0, 0.15), (0.14, W_ + 0.2, 0.32), bevel=0.01, grain=1, mi=0, mi_end=1)
    for k in range(6):   # ramp at +x
        P.box(deck, (L_ / 2 + 0.25 + k * 0.25, 0, 0.27 - k * 0.045), (0.24, W_ * 0.8, 0.06), M=None, bevel=0.005, grain=1, mi=0, mi_end=1, seed=k + 30)
    # rails along the deck sides (so the cattle walk on single file)
    for sy in (-1, 1):
        for sx in (-L_ / 2, 0, L_ / 2): P.box(deck, (sx, sy * (W_ / 2 + 0.1), 0.95), (0.12, 0.12, 1.3), bevel=0.01, grain=2, mi=0, mi_end=1)
        for zz in (0.75, 1.35): P.box(deck, (0, sy * (W_ / 2 + 0.1), zz), (L_ + 0.12, 0.08, 0.14), bevel=0.01, grain=0, mi=0, mi_end=1, seed=int(zz * 10))
    deck.build("scale_deck", [M_plank("#9a7a56", "scale_deck"), P.endgrain_mat("scale_end")], root, sharp=40)
    ir = P.MB()
    for sx in (-L_ / 2 + 0.6, 0, L_ / 2 - 0.6):
        for sy in (-1, 1): P.box(ir, (sx, sy * (W_ / 2 + 0.135), 0.17), (0.08, 0.012, 0.3))
    # beam house: two tall posts, a hood, the dial box
    hx = -L_ / 2 - 0.9
    hb = P.MB()
    for sy in (-0.7, 0.7): P.box(hb, (hx, sy, 2.0), (0.22, 0.22, 4.0), bevel=0.02, grain=2, mi=0, mi_end=1)
    P.box(hb, (hx, 0, 2.95), (0.5, 1.75, 1.75), bevel=0.03, grain=2, mi=2, mi_end=2)   # dial box (painted green)
    P.box(hb, (hx + 0.05, 0, 3.95), (0.8, 2.1, 0.12), bevel=0.02, grain=1, mi=0, mi_end=1)   # hood
    P.box(hb, (hx, 0, 1.25), (0.4, 1.2, 1.4), bevel=0.02, grain=2, mi=2, mi_end=2)   # weigh box
    # cross beam over the deck for the hanging sign
    for sy in (-1, 1): P.box(hb, (L_ / 2 + 0.2, sy * (W_ / 2 + 0.35), 2.4), (0.2, 0.2, 4.8), bevel=0.02, grain=2, mi=0, mi_end=1)
    P.box(hb, (L_ / 2 + 0.2, 0, 4.7), (0.24, W_ + 1.1, 0.24), bevel=0.02, grain=1, mi=0, mi_end=1)
    hb.build("scale_house", [M_plank("#7a5a40", "scale_house"), P.endgrain_mat("scale_end"), M_plank("#2e5a46", "scale_green")], root, sharp=40)
    ir.build("scale_iron", [P.iron_mat("scale_iron", rust_amt=0.3)], root, sharp=30)
    # dial: face plane on the +x side of the dial box (faces +x toward the deck and the buyer)
    dial = plane("dial", 1.5, 1.5, image_mat("dial_face", os.path.join(TEX, "dial.png"), 0.25, coat=0.8), (hx + 0.26, 0, 2.95), (0, 0, math.pi / 2))
    dial.parent = root
    a0, a1 = math.radians(225), math.radians(-45); a = a0 + (a1 - a0) * needle_v / 2000
    nd = P.MB(); P.box(nd, (0.27, 0, 0), (0.6, 0.035, 0.014)); P.box(nd, (-0.06, 0, 0), (0.14, 0.05, 0.014))
    nobj = nd.build("needle", [flat_mat("needle_red", "#b01a14", 0.35, coat=0.6)], None)
    nobj.parent = root; nobj.location = (hx + 0.285, 0, 2.95); nobj.rotation_euler = (math.pi / 2, 0, 0); nobj.rotation_mode = "XYZ"
    nobj.rotation_euler = Euler((0, -a, math.pi / 2), "ZYX")   # rotate in the dial plane
    cap = P.MB(); P.lathe(cap, [(0, 0.03), (0.05, 0.03), (0.06, 0.0), (0, 0)], 20, M=Matrix.Translation((hx + 0.29, 0, 2.95)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    cap.build("needle_cap", [flat_mat("brass", "#b08a40", 0.3, metal=1.0)], root)
    plane("plate_ppp", 1.6, 0.36, image_mat("plate", os.path.join(TEX, "plate_ppp.png"), 0.5), (hx + 0.26, 0, 1.85), (0, 0, math.pi / 2)).parent = root
    # r3b (user 2026-11-29: "make the scale look a bit more like it has glass on it"): a domed glass cover over the dial
    # (Fresnel reflections over a clear see-through layer), a brass bezel ring, and two painted cartoon glint streaks
    Md = Matrix.Translation((hx + 0.262, 0, 2.95)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    gl = P.MB(); P.lathe(gl, [(0.0, 0.1), (0.25, 0.095), (0.48, 0.075), (0.64, 0.04), (0.71, 0.01)], 48, M=Md)
    gm_ = bpy.data.materials.new("dial_glass"); gm_.use_nodes = True; nt = gm_.node_tree; N = nt.nodes; N.remove(N["Principled BSDF"])
    tr = N.new("ShaderNodeBsdfTransparent"); gs_ = N.new("ShaderNodeBsdfGlossy"); gs_.inputs["Roughness"].default_value = 0.03
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.5; mx = N.new("ShaderNodeMixShader")
    nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gs_.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    go = gl.build("dial_glass", [gm_], root, sharp=0); go.visible_shadow = False
    bz = P.MB(); P.lathe(bz, [(0.69, -0.01), (0.8, -0.01), (0.81, 0.05), (0.76, 0.1), (0.7, 0.07)], 48, M=Md)
    bz.build("dial_bezel", [flat_mat("bezel_brass", "#c89a48", 0.28, metal=1.0, coat=0.5)], root, sharp=0)
    sm_ = bpy.data.materials.new("glint_streak"); sm_.use_nodes = True; nt = sm_.node_tree; N = nt.nodes; N.remove(N["Principled BSDF"])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 2.2; tr2 = N.new("ShaderNodeBsdfTransparent"); mx2 = N.new("ShaderNodeMixShader")
    mx2.inputs[0].default_value = 0.5; nt.links.new(tr2.outputs[0], mx2.inputs[1]); nt.links.new(em.outputs[0], mx2.inputs[2]); nt.links.new(mx2.outputs[0], N["Material Output"].inputs["Surface"])
    for (dy, dz, w_, h_) in ((-0.3, 0.2, 0.07, 0.42), (-0.16, 0.3, 0.035, 0.28)):
        st = plane("dial_glint", w_, h_, sm_, (hx + 0.366, dy, 2.95 + dz), (0, 0, math.pi / 2)); st.parent = root
        st.rotation_mode = "XYZ"; st.rotation_euler = (0, math.radians(38), math.pi / 2); st.visible_shadow = False
    return dict(root=root, dial=Vector((x + hx + 0.3, y, 2.95)), deck=Vector((x, y, 0.33)), sign=Vector((x + L_ / 2 + 0.2, y, 3.95)), needle=nobj)


def arch_sign(c, gz):
    """the yard entrance: two posts, a beam along x, the painted 'CATTLE BOUGHT BY WEIGHT' board hanging on chains, facing -y"""
    x, y = c; root = P._root("arch", (x, y, gz(x, y))); mb = P.MB()
    for sx in (-2.6, 2.6): P.box(mb, (sx, 0, 2.5), (0.24, 0.24, 5.0), bevel=0.02, grain=2, mi=0, mi_end=1)
    P.box(mb, (0, 0, 4.95), (5.9, 0.26, 0.26), bevel=0.02, grain=0, mi=0, mi_end=1)
    for sx in (-2.3, 2.3): P.box(mb, (sx * 0.9, 0, 4.6), (0.7, 0.14, 0.14), M=Matrix.Rotation(0.7 * (1 if sx > 0 else -1), 4, "Y"), grain=0)
    P.box(mb, (0, 0.04, 3.85), (3.2, 0.06, 0.96), bevel=0.01, grain=0, mi=0, mi_end=1)
    mb.build("arch_wood", [M_plank("#6a4a30", "arch_wood"), P.endgrain_mat("arch_end")], root, sharp=40)
    ch = P.MB()
    for sx in (-1.3, 1.3): P.sweep(ch, [(sx, 0.0, 4.82), (sx, 0.0, 4.33)], 0.012, segs=6)
    ch.build("arch_chain", [P.iron_mat("chain", rust_amt=0.5)], root)
    plane("sign_weight", 3.0, 3.0 * 700 / 2400, image_mat("sign_w", os.path.join(TEX, "sign_weight.png"), 0.6), (0, -0.002, 3.85), (0, 0, 0)).parent = root
    return root


def trough(loc, rot_z=0.0, L_=2.6):
    x, y, z = loc; root = P._root("trough", (x, y, z), rot_z); mb = P.MB()
    P.box(mb, (0, 0, 0.05), (L_, 0.75, 0.08), grain=0, mi=0, mi_end=1)
    for sy in (-1, 1): P.box(mb, (0, sy * 0.35, 0.35), (L_, 0.06, 0.6), grain=0, mi=0, mi_end=1, jitter=0.004)
    for sx in (-1, 1): P.box(mb, (sx * L_ / 2, 0, 0.35), (0.06, 0.75, 0.6), grain=1, mi=0, mi_end=1)
    mb.build("trough_wood", [M_plank("#6a5a48", "trough"), P.endgrain_mat("trough_end")], root, sharp=40)
    wm = water_mat(deep="#2a4038", rough=0.02, wave=0.08, scale=3.0)
    w = water_box("trough_water", -L_ / 2 + 0.04, L_ / 2 - 0.04, -0.31, 0.31, 0.56, 0.45, wm, res=(20, 6)); w.parent = root
    return root


# ============================================================== road + city
def telegraph_line(y0, y1, x, gz, step=45.0, seed=3):
    mb = P.MB(); rng = random.Random(seed); tops = []
    y = y0
    while y < y1:
        z = gz(x, y); hh = 6.0 + rng.uniform(-0.2, 0.2)
        P.tube(mb, (x, y, z - 0.3), (x + rng.uniform(-0.05, 0.05), y, z + hh), 0.1, segs=8, nlen=3)
        P.box(mb, (x, y, z + hh - 0.4), (1.4, 0.1, 0.1), grain=0)
        tops.append((x, y, z + hh - 0.33)); y += step
    mb.build("poles", [M_post()], None, sharp=0)
    wm = P.MB()
    for dx in (-0.55, 0.55):
        for a, b in zip(tops, tops[1:]):
            pts = [(a[0] + dx, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - 0.5 * math.sin(math.pi * t)) for t in [k / 10 for k in range(11)]]
            P.sweep(wm, pts, 0.008, segs=4)
    wm.build("wires", [flat_mat("wire", "#1a1a1a", 0.5)], None, sharp=0)


def skyline(cx, cy, width, depth=120, seed=9, haze_col="#c8c4c0", haze_d=(200, 1400, 0.82)):
    """1860s city far up the road: brick and plaster blocks, a church spire, a domed hall, chimneys and smokestacks with
    smoke, all melting into the haze"""
    rng = random.Random(seed); mats = [P.tex_mat("city_brick", "castle_brick_01", "#8a5a46", size=3.0, contrast=0.4), P.tex_mat("city_plaster", "white_plaster_rough_01", "#c8bca8", size=4.0, contrast=0.3),
                                      flat_mat("city_roof", "#4a4448", 0.8), flat_mat("city_win", "#2a2a30", 0.4)]
    for m in mats:
        if m.node_tree.nodes.get("haze_done") is None: _haze_mix(m, haze_col, haze_d)
    mb = P.MB(); x = cx - width / 2
    while x < cx + width / 2:
        w = rng.uniform(12, 30); h = rng.uniform(10, 34); d = rng.uniform(15, depth); y = cy + rng.uniform(-20, 40)
        mi = rng.choice((0, 0, 1)); P.box(mb, (x + w / 2, y + d / 2, h / 2), (w, d, h), grain=2, mi=mi, mi_end=mi)
        if rng.random() < 0.6:   # pitched roof
            P.box(mb, (0, 0, 0), (w + 1, d * 0.72, 0.6), M=Matrix.Translation((x + w / 2, y + d / 2, h + d * 0.18)) @ Matrix.Rotation(0.6, 4, "X"), mi=2)
        for k in range(int(w / 4)):   # window rows
            for r in range(int(h / 4.5)):
                P.box(mb, (x + 2 + k * 4, y - 0.05, 3 + r * 4.2), (1.3, 0.1, 2.2), mi=3)
        if rng.random() < 0.35: P.box(mb, (x + rng.uniform(2, w - 2), y + d / 2, h + 4), (1.4, 1.4, 8), mi=0)
        x += w + rng.uniform(0, 4)
    # church spire and a dome
    P.box(mb, (cx - width * 0.18, cy + 10, 30), (10, 10, 60), mi=1); P.lathe(mb, [(0, 0), (6, 0), (0, 34)], 4, M=Matrix.Translation((cx - width * 0.18, cy + 10, 60)) @ Matrix.Rotation(math.pi / 4, 4, "Z"), mi=2)
    P.box(mb, (cx + width * 0.12, cy + 30, 18), (34, 30, 36), mi=1)
    P.lathe(mb, [(0, 0)] + [(16 * math.cos(t * math.pi / 2 / 10), 16 * math.sin(t * math.pi / 2 / 10) + 0.0) for t in range(11)][::-1][:-1] + [(0, 16)] if False else [(16, 0), (15, 6), (12, 11), (7, 14.5), (0, 16)], 32,
            M=Matrix.Translation((cx + width * 0.12, cy + 30, 36)), mi=2)
    for k in range(5):   # smokestacks
        sx = cx + rng.uniform(-width / 2, width / 2); P.tube(mb, (sx, cy + 60, 0), (sx, cy + 60, rng.uniform(35, 55)), 1.6, segs=12, mi=0)
        mist((sx + 25, cy + 60, 75), (60, 40, 50), 0.05, 50, color="#9a948e", scale=0.04, name="smoke%d" % k)
    mb.build("city", mats, None, sharp=30)


# ============================================================== herd (baked, instanced)
_VARIANTS = []


def cow_variant(seed, action, frame, **kw):
    """build one live toon cow at the origin facing +X, pose it at frame, bake every part to a static mesh in its own
    collection (instanced by herd()); the live rig is deleted"""
    sc = bpy.context.scene; before = set(bpy.data.objects)
    arm = TC.make_cow(seed=seed, at=(0, 0, 0), yaw=0.0, action=action, frame=frame, **kw)
    new = [o for o in bpy.data.objects if o not in before]
    sc.frame_set(frame); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    col = bpy.data.collections.new("cowv_%d_%s_%d_%d" % (seed, action, frame, len(_VARIANTS)))
    ink = TC.ink_mat()
    for o in new:
        if o.type != "MESH": continue
        oe = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(oe, preserve_all_data_layers=True, depsgraph=dg)
        if o.name.endswith("_ink"):
            me.materials.clear(); me.materials.append(ink)
        b = bpy.data.objects.new(o.name + "_b", me); b.matrix_world = oe.matrix_world.copy(); col.objects.link(b)
        for a in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"): setattr(b, a, getattr(o, a))
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    _VARIANTS.append(col)
    return col


def herd(points, variants, rng, name="herd", jitter_yaw=0.35, scale=(0.94, 1.06)):
    """points: [(x, y, z, yaw)] -> one collection-instance empty per cow (shared geometry)"""
    out = []
    for (x, y, z, yaw) in points:
        e = bpy.data.objects.new(name, None); e.instance_type = "COLLECTION"; e.instance_collection = rng.choice(variants)
        e.location = (x, y, z); e.rotation_euler = (0, 0, yaw + rng.uniform(-jitter_yaw, jitter_yaw)); s = rng.uniform(*scale); e.scale = (s, s, s)
        link(e); out.append(e)
    return out


def pack(region, n, gz, face, rng, spacing=1.35, tries=20000):
    """n cow positions inside region(x, y)->bool, kept spacing apart (cows are ~2.5 x 0.9), each facing face(x, y) -> yaw"""
    pts = []; t = 0
    bx = region.bounds
    while len(pts) < n and t < tries:
        t += 1; x = rng.uniform(bx[0], bx[1]); y = rng.uniform(bx[2], bx[3])
        if not region(x, y): continue
        ok = True
        for (px, py, _, _) in pts[-400:]:
            if (px - x) ** 2 * 0.45 + (py - y) ** 2 * 0.45 < spacing * spacing: ok = False; break
        if ok: pts.append((x, y, gz(x, y), face(x, y)))
    return pts


class Region:
    def __init__(self, fn, bounds): self.fn = fn; self.bounds = bounds
    def __call__(self, x, y): return self.fn(x, y)


# ============================================================== the settings
def corral_gz(x, y):
    """gentle undulation + hoof-churned ruts inside the pen; no mounds (w8 rule) - the relief is in the detail"""
    base = 0.14 * fbm(x, y, 0.05, 3, 1.0) + 0.04 * fbm(x, y, 0.45, 3, 2.0)
    d = _pen_d(x, y)
    churn = 0.025 * fbm(x, y, 1.6, 2, 9.0) * max(0.0, min(1.0, -d / 2.0 + 0.5))
    rise = max(0.0, (math.hypot(x, y - 10) - 80)) ** 1.3 * 0.02
    return base + churn + rise


CORRAL_C, CORRAL_R = (0.0, 10.0), (17.0, 13.0)   # one wide oval pen (user r2: "make the fence a lot wider", "all in one pen")


def _pen_d(x, y):
    """signed distance-ish to the pen fence (negative inside)"""
    return (math.hypot((x - CORRAL_C[0]) / CORRAL_R[0], (y - CORRAL_C[1]) / CORRAL_R[1]) - 1.0) * min(CORRAL_R)


def corral_pts(n=40):
    pts = []
    for i in range(n):
        a = -math.pi / 2 + 2 * math.pi * i / n; k = 1 + 0.025 * math.sin(3 * a + 1)
        pts.append((CORRAL_C[0] + CORRAL_R[0] * k * math.cos(a), CORRAL_C[1] + CORRAL_R[1] * k * math.sin(a)))
    return pts


CAMP = (-24.0, -1.0)


def smoke(c, height=7.0, width=1.4, density=1.2, color="#8a8a90", lean=(0.25, 0.1), name="smoke"):
    """a soft rising smoke column: noise density inside a cone that widens and leans with height, fading at the top"""
    x, y, z = c; H = height
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + lean[0] * H / 2, y + lean[1] * H / 2, z + H / 2)); o = bpy.context.active_object; o.name = name
    o.scale = (width * 2.2 + abs(lean[0]) * H, width * 2.2 + abs(lean[1]) * H, H)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; N.remove(N["Principled BSDF"])
    v = N.new("ShaderNodeVolumePrincipled"); v.inputs["Color"].default_value = lin(color); v.inputs["Anisotropy"].default_value = 0.3
    g = N.new("ShaderNodeNewGeometry"); sx = N.new("ShaderNodeSeparateXYZ"); L(g.outputs["Position"], sx.inputs[0])

    def mth(op, a, b):
        n_ = N.new("ShaderNodeMath"); n_.operation = op
        for i, s_ in enumerate((a, b)):
            if isinstance(s_, (int, float)): n_.inputs[i].default_value = s_
            else: L(s_, n_.inputs[i])
        return n_.outputs[0]
    t = mth("DIVIDE", mth("SUBTRACT", sx.outputs["Z"], z), H)                       # 0 at the fire, 1 at the top
    cx_ = mth("ADD", x, mth("MULTIPLY", t, lean[0] * H)); cy_ = mth("ADD", y, mth("MULTIPLY", t, lean[1] * H))
    dx = mth("SUBTRACT", sx.outputs["X"], cx_); dy = mth("SUBTRACT", sx.outputs["Y"], cy_)
    r = mth("SQRT", mth("ADD", mth("MULTIPLY", dx, dx), mth("MULTIPLY", dy, dy)), 0.0)
    rad = mth("ADD", 0.25 * width, mth("MULTIPLY", t, width))                         # widening plume
    core = mth("MAXIMUM", mth("SUBTRACT", 1.0, mth("DIVIDE", r, rad)), 0.0)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9 / width; nz.inputs["Detail"].default_value = 5; nz.inputs["Roughness"].default_value = 0.6
    L(g.outputs["Position"], nz.inputs["Vector"])
    nr = N.new("ShaderNodeMapRange"); nr.inputs["From Min"].default_value = 0.38; nr.inputs["From Max"].default_value = 0.72; L(nz.outputs["Fac"], nr.inputs["Value"])
    fade = mth("MULTIPLY", mth("MINIMUM", mth("MULTIPLY", t, 6.0), 1.0), mth("POWER", mth("MAXIMUM", mth("SUBTRACT", 1.0, t), 0.0), 1.3))
    d = mth("MULTIPLY", mth("MULTIPLY", mth("MULTIPLY", core, nr.outputs["Result"]), fade), density)
    L(d, v.inputs["Density"]); L(v.outputs[0], N["Material Output"].inputs["Volume"]); o.data.materials.append(m); o.visible_shadow = False
    return o


def lamp_post(x, y, gz, arm_dir=0.0, lit=True, strength=60.0, h=2.3, name="lamp_post"):
    """a stout post with an iron arm; the lantern HANGS from a hook under the arm (user r2: no lantern perched on a post)"""
    z = gz(x, y); mb = P.MB()
    P.tube(mb, (x, y, z - 0.3), (x, y, z + h), 0.1, segs=10, nlen=3)
    mb.build(name + "_post", [M_post()], None, sharp=0)
    ax, ay = math.cos(arm_dir), math.sin(arm_dir); L_ = 0.75
    mi = P.MB(); P.sweep(mi, [(x, y, z + h - 0.15), (x + ax * L_, y + ay * L_, z + h - 0.15), (x + ax * L_, y + ay * L_, z + h - 0.3)], 0.02, segs=6)
    P.sweep(mi, [(x, y, z + h - 0.55), (x + ax * 0.4, y + ay * 0.4, z + h - 0.17)], 0.015, segs=6)
    mi.build(name + "_arm", [P.iron_mat("lamp_iron", rust_amt=0.4)], None, sharp=30)
    lx, ly = x + ax * L_, y + ay * L_
    lan = P.lantern((lx, ly, z + h - 0.3 - 0.36), height=0.34, lit=lit, strength=strength)
    if lit: point((lx, ly, z + h - 0.45), strength * 0.75, "#ffae5c", radius=0.2, name=name + "_glow")   # r3d: a lamp - softer, weaker shadows than the moon
    return lan


def farm_backdrop(gz, night=False, seed=5, skip=()):
    """the ranch around the pen: red barn + silos + hay behind the camp, farmhouse, windmill, water tower, a far barn"""
    out = {}
    if "barn" not in skip:
        out["barn"] = F.barn((-34.0, 16.0, gz(-34, 16) - 0.1), math.radians(28), night=night)
        F.silo((-44.0, 26.0, gz(-44, 26) - 0.1)); F.silo((-40.5, 30.5, gz(-40.5, 30.5) - 0.1), H=9.0, R=1.8, name="silo2")
        F.hay((-26.5, 8.5, gz(-26.5, 8.5)), 0.5); F.hay((-28.5, 22.5, gz(-28.5, 22.5)), -0.3, layers=(2, 1))
    F.farmhouse((36.0, 22.0, gz(36, 22) - 0.05), math.radians(-35), night=night)
    out["windmill"] = F.windmill((22.0, 34.0, gz(22, 34) - 0.05), math.radians(-20), spin=0.4)
    F.water_tower((-12.0, 44.0, gz(-12, 44) - 0.05), 0.3)
    F.barn((58.0, 52.0, gz(58, 52) - 0.1), math.radians(-55), s=0.8, color="#8a3a2e", name="barn_far", night=night)
    # r3 (user: "distant fields of corn"): late-summer corn in rows behind the ranch, a scarecrow in the near one
    corn_field((-72, -48, 30, 58), gz, math.radians(8), night, seed=1)
    corn_field((-9, 19, 47, 60), gz, math.radians(-4), night, seed=2, scarecrow=(4.0, 52.0))
    corn_field((40, 76, 28, 44), gz, math.radians(12), night, seed=3)
    if night:   # warm windows and an open barn door glowing so the background reads at night (user r2: slide 16 too dark)
        for nm, c, e in (("barn_glow", (-34.0 + 7.4 * math.sin(math.radians(28)), 16.0 - 7.4 * math.cos(math.radians(28)), 1.6), 900),
                         ("house_glow", (36.0 - 3.6 * math.sin(math.radians(35)), 22.0 - 3.6 * math.cos(math.radians(35)), 1.7), 500)):
            point(c, e, "#ffb060", radius=0.8, name=nm)
        for m in bpy.data.materials:
            if m.name in ("farm_barn_door_dark", "farm_window"):
                b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = lin("#ffb060"); b.inputs["Emission Strength"].default_value = 2.2 if "window" in m.name else 0.35
    return out


def ground_litter(region, gz, n_straw=1800, n_sticks=60, n_pebbles=140, seed=7, night=False):
    """r3: what a used pen floor has: wisps of straw dragged about, dropped sticks and twigs, a few pale pebbles"""
    rng = random.Random(seed); mb = P.MB(); k = 0; tries = 0
    while k < n_straw and tries < n_straw * 20:
        tries += 1; p = region(rng)
        if p is None: continue
        x, y = p
        for _ in range(rng.randint(3, 9)):   # a little clump of strands
            a = rng.uniform(0, 6.28); L_ = rng.uniform(0.08, 0.26); dx, dy = rng.gauss(0, 0.12), rng.gauss(0, 0.12)
            M = Matrix.Translation((x + dx, y + dy, gz(x + dx, y + dy) + 0.004)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(rng.uniform(-0.15, 0.15), 4, "Y")
            P.box(mb, (0, 0, 0), (L_, rng.uniform(0.004, 0.008), 0.004), M=M)
        k += 1
    mb.build("pen_straw", [P.M_straw("loose_straw", "#d8b060" if not night else "#8a8a80", "#b08a40" if not night else "#6a6a66")], None, sharp=0)
    scatter_kit("dry_branches_medium_01", n_sticks, region, gz, (0.03, 0.08), seed=seed + 1)
    scatter_kit("stone_01", n_pebbles, region, gz, (0.025, 0.08), seed=seed + 2, tint="#e0d6c4" if not night else "#a8a8b0")


_CORN = {}


def corn_kit(night=False):
    """four corn plants (stalk, strap leaves arching out and drooping, a tassel, an ear in its husk) -> collections"""
    if night in _CORN: return _CORN[night]
    cols = []
    green, dry = ("#7a8a36", "#c8aa5a") if not night else ("#3a4a40", "#6a6a5a")
    mg = flat_mat("corn_leaf_%d" % night, green, 0.6); md = flat_mat("corn_dry_%d" % night, dry, 0.7)
    for v in range(4):
        r = random.Random(40 + v); H = r.uniform(1.9, 2.5); mb = P.MB()
        P.tube(mb, (0, 0, 0), (0, 0, H), 0.02, segs=6, rfn=lambda t: 1.0 - 0.5 * t)
        for i in range(7):   # leaves: low ones dry and droopy
            z0 = H * (0.12 + 0.11 * i); a = i * 2.4 + r.uniform(-0.4, 0.4); L_ = r.uniform(0.55, 0.85) * (1.0 - 0.05 * i); bm = bmesh.new()
            d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0)); prev = None
            for j in range(7):
                t = j / 6; w = 0.055 * math.sin(math.pi * min(0.95, t * 0.9 + 0.05)) + 0.004
                c = Vector((0, 0, z0)) + d * (L_ * t) + Vector((0, 0, L_ * (0.55 * t - 0.75 * t * t * (1.2 if i < 3 else 0.8))))
                row = (bm.verts.new(c - side * w), bm.verts.new(c + side * w))
                if prev: bm.faces.new((prev[0], prev[1], row[1], row[0]))
                prev = row
            me = bpy.data.meshes.new("cl"); bm.to_mesh(me); bm.free()
            mb_add_mesh(mb, me, 1 if i < 2 else 0)
        for k in range(5):   # tassel
            a = k * 1.25; P.tube(mb, (0, 0, H), (0.12 * math.cos(a), 0.12 * math.sin(a), H + 0.22), 0.006, segs=4, mi=1)
        P.lathe(mb, [(0, 0), (0.035, 0.04), (0.04, 0.12), (0.03, 0.2), (0, 0.26)], 8, M=Matrix.Translation((0.03, 0, H * 0.5)) @ Matrix.Rotation(0.4, 4, "Y"), mi=1)
        col = bpy.data.collections.new("corn_%d_%d" % (v, night)); o = mb.build("corn_plant_%d" % v, [mg, md], None, sharp=0)
        for c_ in o.users_collection: c_.objects.unlink(o)
        col.objects.link(o); cols.append(col)
    _CORN[night] = cols
    return cols


def mb_add_mesh(mb, me, mi):
    """append a plain mesh's verts/faces into a props_lib MB (flat UVs)"""
    base = len(mb.v)
    for vv in me.vertices: mb.v.append(tuple(vv.co)); mb.col.append((1.0, 1.0, 1.0, 1.0))
    for f in me.polygons:
        mb.f.append(tuple(base + i for i in f.vertices)); mb.mi.append(mi); mb.uv.append([(0.0, 0.0)] * len(f.vertices))
    bpy.data.meshes.remove(me)


def corn_field(rect, gz, rot, night=False, seed=1, scarecrow=None):
    """rows of corn filling rect (x0, x1, y0, y1), rows turned by rot, plants jittered and leaning a little"""
    cols = corn_kit(night); rng = random.Random(seed * 17); x0, x1, y0, y1 = rect; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ca, sa = math.cos(rot), math.sin(rot); hw, hh = (x1 - x0) / 2, (y1 - y0) / 2
    u = -hw
    while u < hw:
        v = -hh
        while v < hh:
            x = cx + u * ca - v * sa + rng.gauss(0, 0.06); y = cy + u * sa + v * ca + rng.gauss(0, 0.06)
            e = bpy.data.objects.new("corn", None); e.instance_type = "COLLECTION"; e.instance_collection = rng.choice(cols)
            s = rng.uniform(0.85, 1.12); e.scale = (s, s, s); e.location = (x, y, gz(x, y) - 0.03)
            e.rotation_euler = (rng.gauss(0, 0.05), rng.gauss(0, 0.05), rng.uniform(0, 6.28)); link(e)
            v += rng.uniform(0.36, 0.48)
        u += 0.95
    if scarecrow:
        sx, sy = scarecrow; mb = P.MB(); z = gz(sx, sy)
        P.tube(mb, (sx, sy, z), (sx, sy, z + 2.6), 0.04, segs=6); P.tube(mb, (sx - 0.75, sy, z + 2.0), (sx + 0.75, sy, z + 2.0), 0.035, segs=6)
        mb.build("scarecrow_post", [P.M_wood("shed_post", "#6a4e38", tex="rough_wood", size=0.8, contrast=0.8)], None, sharp=40)
        cl = P.MB(); P.box(cl, (sx, sy, z + 1.75), (0.5, 0.26, 0.75), bevel=0.06); P.box(cl, (sx, sy, z + 2.0), (1.4, 0.2, 0.2), bevel=0.05)
        cl.build("scarecrow_shirt", [flat_mat("scarecrow_shirt", "#9a3a2a" if not night else "#4a3a40", 0.9)], None, sharp=40)
        hd = P.MB(); P.lathe(hd, [(0, 0), (0.16, 0.05), (0.19, 0.2), (0.15, 0.34), (0, 0.38)], 12, M=Matrix.Translation((sx, sy, z + 2.15)))
        P.lathe(hd, [(0, 0), (0.42, 0.0), (0.42, 0.03), (0.17, 0.05), (0.15, 0.25), (0, 0.27)], 16, M=Matrix.Translation((sx, sy, z + 2.48)))
        hd.build("scarecrow_head", [P.M_straw("scarecrow_straw")], None, sharp=40)


def camp_dressing(gz, cam=None, seed=13):
    """r3b (user 2026-11-29: "in the campfire one the ground looks way too plain, there needs to be more there"): a camp
    people actually live at - a trampled ring of dirt with straw, kindling, ash and charcoal round the stones, dry tufts
    further out, a pot hanging over the fire on an iron rack, a coffee pot and tin cups on a flat rock, bedrolls, a crate
    with a lit lantern, a bucket, saddle bags of feed, an axe in a chopping block with split wood round it"""
    cx, cy = CAMP; rng = random.Random(seed)
    def clear_cam(x, y, r=1.3): return cam is None or math.hypot(x - cam.location.x, y - cam.location.y) > r
    def ring(r0, r1):
        def f(r):
            a = r.uniform(0, 6.283); d = math.sqrt(r.uniform(r0 * r0, r1 * r1)); x, y = cx + d * math.cos(a), cy + d * math.sin(a)
            return (x, y) if clear_cam(x, y) else None
        return f
    ground_litter(ring(0.9, 9.0), gz, n_straw=900, n_sticks=90, n_pebbles=160, seed=seed, night=True)
    scatter_kit("stone_01", 70, ring(0.55, 1.15), gz, (0.03, 0.07), seed=seed + 1, tint="#2a2624")      # charcoal + ash bits
    grass_scatter(520, ring(2.6, 11.0), gz, ("#1a1e20", "#4a5038", "#9a8a60"), (0.14, 0.42), seed=seed + 2, shadow=False, low=2, wide=0.9)
    z0 = gz(cx, cy)
    rk = P.pot_rack((cx, cy, z0), rot_z=math.radians(27), width=1.3, height=1.25, chain_to=0.72, name="camp_rack")
    P.cauldron((cx, cy, z0 + 0.5), radius=0.2, ladle=False, stew=True, name="camp_pot")
    fr_ = (cx + 0.95, cy - 0.85); zr = gz(*fr_)                                                       # flat rock + coffee things
    rkm = P.MB(); P.box(rkm, (fr_[0], fr_[1], zr + 0.05), (0.58, 0.44, 0.16), bevel=0.07, bsegs=3, jitter=0.045, seed=3)
    rkm.build("camp_rock", [P.tex_mat("camp_rock_m", os.path.join(P.ASSETS, "stone_01", "textures", "stone_01_diff_1k.jpg"), "#7a7470", contrast=0.6, size=0.35, proj="BOX", rough=0.85, bump=0.3)], None, sharp=60)
    tin = P.MB()
    P.lathe(tin, [(0.0, 0.0), (0.075, 0.0), (0.085, 0.16), (0.055, 0.2), (0.02, 0.23), (0.0, 0.24)], 24, M=Matrix.Translation((fr_[0] - 0.08, fr_[1], zr + 0.13)))
    P.tube(tin, (fr_[0] - 0.01, fr_[1], zr + 0.24), (fr_[0] + 0.07, fr_[1], zr + 0.31), 0.012, segs=5)   # spout
    for k, (dx, dy) in enumerate(((0.14, 0.1), (0.17, -0.1), (-0.2, -0.13))):
        P.lathe(tin, [(0.0, 0.0), (0.04, 0.0), (0.045, 0.085), (0.04, 0.085), (0.035, 0.01), (0.0, 0.01)], 18, M=Matrix.Translation((fr_[0] + dx, fr_[1] + dy, zr + 0.13)))
    tin.build("camp_tinware", [P.solid_mat("enamel_tin", "#3a5a7a", rough=0.35, metal=0.4, coat=0.5)], None, sharp=40)
    can = P.MB()   # bedrolls: canvas rolls with leather straps
    for (bx, by, rz) in ((cx - 2.9, cy - 1.4, 0.4), (cx + 3.2, cy - 0.2, -1.2), (cx - 0.6, cy + 2.9, 0.1)):
        if not clear_cam(bx, by): continue
        M = Matrix.Translation((bx, by, gz(bx, by) + 0.17)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
        P.lathe(can, [(0.0, -0.45), (0.17, -0.45), (0.18, -0.4), (0.18, 0.4), (0.17, 0.45), (0.0, 0.45)], 24, M=M)
    can.build("camp_bedrolls", [P.M_canvas("bedroll", "#8a6a4a")], None, sharp=40)
    for (kx, ky) in ((cx - 2.8, cy + 2.4),):                                                         # crate + lit lantern
        P.crate((kx, ky, gz(kx, ky)), size=0.5, rot_z=0.4, name="camp_crate")
        P.lantern((kx, ky, gz(kx, ky) + 0.5), 0.0, height=0.3, lit=True, strength=18.0, name="camp_lantern")
    asset("wooden_bucket_01", (cx + 3.6, cy + 1.2, gz(cx + 3.6, cy + 1.2)), 0.6, 0.34)
    sb = bmesh.new()   # feed sacks slumped against the bench end
    for (sx2, sy2, sr, sh) in ((cx - 3.3, cy + 0.9, 0.24, 0.4), (cx - 3.55, cy + 0.55, 0.21, 0.32)):
        r_ = bmesh.ops.create_icosphere(sb, subdivisions=3, radius=1.0)
        for v in r_["verts"]:
            n_ = noise.noise(v.co * 1.8 + Vector((sx2, sy2, 0)))
            v.co = Vector((sx2 + v.co.x * sr * (1 + 0.15 * n_), sy2 + v.co.y * sr * 0.8, gz(sx2, sy2) + sh * 0.5 + v.co.z * sh * 0.5 * (1 + 0.2 * n_)))
    me = bpy.data.meshes.new("camp_sacks"); sb.to_mesh(me); sb.free()
    for pg in me.polygons: pg.use_smooth = True
    so = link(bpy.data.objects.new("camp_sacks", me)); so.data.materials.append(P.M_canvas("feed_sack", "#cdbb92"))
    bx, by = cx + 2.6, cy + 3.1; bz = gz(bx, by)                                                     # chopping block + axe
    cb = P.MB(); P.lathe(cb, [(0.0, 0.0), (0.3, 0.0), (0.31, 0.45), (0.0, 0.45)], 28, M=Matrix.Translation((bx, by, bz)))
    P.tube(cb, (bx + 0.05, by, bz + 0.47), (bx + 0.42, by - 0.15, bz + 0.98), 0.02, segs=8)
    for k in range(6):
        a = rng.uniform(0, 6.28); d = rng.uniform(0.45, 0.9); px, py = bx + d * math.cos(a), by + d * math.sin(a)
        P.box(cb, (px, py, gz(px, py) + 0.06), (0.32, 0.1, 0.09), M=None, bevel=0.01, jitter=0.01, seed=k)
    cb.build("camp_block", [P.M_wood("chop_wood", "#8a6a48", tex="rough_wood", size=0.6, contrast=0.8)], None, sharp=40)
    ax = P.MB(); P.box(ax, (bx + 0.02, by + 0.01, bz + 0.47), (0.2, 0.025, 0.11), bevel=0.01)
    ax.build("camp_axe", [P.iron_mat("axe_iron", rust_amt=0.2)], None, sharp=40)


def build_corral(time="dusk", herd_n=60, herd_mode="salt", salt=1.0, wagon_tip=0.0, wagon_load=0.0, seed=1, cam=None, lean_in=True, skinny=1.0, campfire_on=False,
                 cart=(0.6, 2.4), cart_rot=-130.0, lantern_at=None, licks=False, barrow=None, pasture=False, bright=0.0):
    """S1 (dusk), S2 (campfire) and S3 (night), r2: one wide oval pen with the ranch around it (barn, silos, house,
    windmill, water tower), cloud skies, a few skinny cows (60, not 600), the tip cart inside the pen"""
    gz = corral_gz
    if time == "dusk":
        # r2: a cloudy sky painted to dusk (peach clouds, orange horizon, deeper blue overhead) - the user wants clouds
        sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 1.0, sky_only=(0.85, 0.85), sun_az=200, sat=1.3, grad=("#ffa060", "#ffc8a0", "#d0a088"))   # r4 v5 (director note 9): warm carried up to the zenith - wide portrait frames showed a blue band at the top
        s = sun(sky_sun_az(200), 12.0, 8.5, "#ffa860", angle=KEY_ANGLE); key = key_from_sun(s); bounce_fill(s, 0.4, "#ffc8a0")   # r3d: the lamp sits where the sky's sun glows
        haze((0, 30, 12), (320, 320, 24), 0.0006, "#ffcf9a", 0.6)
        hc = "#e8a880"; gt = ("#3a3018", "#8a7a3a", "#e8b866"); leaf = "#8a8a4a"
    elif time == "campfire":
        sky("kloppenheim_07_puresky_4k.hdr", 1.0, rot=40, sky_only=(1.6, 0.6), tint="#c0b0ff", sat=1.3)
        s = sun(108, 25.0, 2.6, "#b8c6ff", angle=0.6, name="moon"); key = None   # r3: was 1.4 + exposure 0.55 - too dark to read
        moon_disc(108, 25.0, center=(CAMP[0], CAMP[1], 1.5))
        star_dome(center=(CAMP[0], CAMP[1], 0.0))
        ld = bpy.data.lights.new("sky_fill", "SUN"); ld.energy = 0.6; ld.color = lin("#8a9ae0")[:3]; ld.angle = math.radians(50)   # r3d: broad ambient fill - soft diffuse shadow only
        fo = link(bpy.data.objects.new("sky_fill", ld)); fo.rotation_euler = (math.radians(25), 0, math.radians(160))
        bpy.context.scene.view_settings.exposure = 1.0
        haze((0, 20, 12), (320, 320, 24), 0.0006, "#a8a8d0", 0.3)
        hc = "#4a4870"; gt = ("#1a1e20", "#4a5038", "#9a8a60"); leaf = "#4a5a48"
    else:   # night: a bright storybook moon, blue fill, warm windows - the background must read
        sky("kloppenheim_07_puresky_4k.hdr", 1.0, rot=40, sky_only=(1.7, 0.75), tint="#a8b8ff", sat=1.25)
        s = sun(205, 32, 4.2, "#b8ccff", angle=0.5, name="moon"); key = key_from_sun(s); moon_disc(205, 32, center=(0, 10, 1.5)); star_dome(center=(0, 10, 0.0))
        ld = bpy.data.lights.new("sky_fill", "SUN"); ld.energy = 0.7; ld.color = lin("#7a90d8")[:3]; ld.angle = math.radians(50)   # r3d: broad ambient fill - soft diffuse shadow only
        fo = link(bpy.data.objects.new("sky_fill", ld)); fo.rotation_euler = (math.radians(20), 0, math.radians(-20))
        haze((0, 30, 12), (320, 320, 24), 0.0006, "#9aaee0", 0.4)
        mist((0, 14, 0.6), (90, 70, 1.6), 0.018, 1.0, color="#c8d4f0", scale=0.07)
        bpy.context.scene.view_settings.exposure = 0.95
        hc = "#2e3c60"; gt = ("#14202a", "#3a4a50", "#9aaab0"); leaf = "#4a5a6a"
    if bright:   # r3c (user: shot 2 "still a little dark")
        bpy.context.scene.view_settings.exposure = bpy.context.scene.view_settings.exposure + bright; s.data.energy *= 1.0 + 0.5 * bright
    night = time in ("night", "campfire")
    dirt = ("park_dirt", "#8a6a4a" if not night else "#6a6a74", 3.0, 0.7)
    trampled = ("brown_mud_dry", "#7a5a40" if not night else "#565664", 2.5, 0.8)
    grassy = ("sparse_grass", "#7a7a3a" if time == "dusk" else "#4a5a50", 3.5, 0.6)
    gm = ground_mat("corral_ground", [grassy, dirt, trampled], haze_col=hc, haze_d=(120, 900, 0.85))
    inside = lambda x, y: max(0.0, min(1.0, -_pen_d(x, y) / 1.5))
    track = lambda x, y: max(inside(x, y), max(0.0, 1 - math.hypot(x - CAMP[0], y - CAMP[1]) / 6.0), max(0.0, 1 - abs(y - 3.0) / 2.0) * (1 if x < -15 else 0))
    ground("ground", (260, 260), (300, 300), gz, gm, {"g1": lambda x, y: max(track(x, y), 0.0), "g2": inside}, center=(0, 20))
    hm = ground_mat("hills", [("forest_ground_04", "#6a6a3a" if time == "dusk" else "#2e3a48", 8, 0.4), ("dry_ground_01", "#8a7050", 8, 0.4)], haze_col=hc, haze_d=(150, 1400, 0.6))
    hill_ring("hills", 0, 20, 125, 900, 140, hm, seed=2.0)
    # ONE pen: a single oval fence with a gate gap on the camp side
    pts = corral_pts(); fence(pts, gz, closed=True, seed=seed, skip=(16,))
    farm = farm_backdrop(gz, night=night)
    # the tip cart inside the pen + the salt it dumps (the pile sits off the cart's open tail)
    cx_, cy_ = cart; rz = math.radians(cart_rot)
    if barrow == "anim":   # r3 clip: anim_s01.py walks it in, tips it and pours the salt; the pile grows there
        wr, bed, tail, back = wheelbarrow((cx_, cy_, gz(cx_, cy_)), rot_z=rz, roll=0.0, load=wagon_load, scale=1.4)
        back = Vector((back.x, back.y, 0)).normalized()
        salt_at = Vector((cx_, cy_, 0)) + back * 2.1; salt_at.z = gz(salt_at.x, salt_at.y); salt = 0.0
    elif barrow is not None:   # r3 (user): the salt comes in a wheelbarrow that goes over and dumps it out
        wr, bed, tail, back = wheelbarrow((cx_, cy_, gz(cx_, cy_)), rot_z=rz, roll=barrow, load=wagon_load)
        back = Vector((back.x, back.y, 0)).normalized()
        salt_at = Vector((tail.x, tail.y, 0)) + back * 0.75; salt_at.z = gz(salt_at.x, salt_at.y)
    else:
        wr, bed, tail = tip_cart((cx_, cy_, gz(cx_, cy_)), rot_z=rz, tip=wagon_tip, load=wagon_load)
        back = Vector((-math.cos(rz), -math.sin(rz), 0))
        salt_at = Vector((tail.x, tail.y, 0)) + back * 1.5; salt_at.z = gz(salt_at.x, salt_at.y)
    if salt > 0:
        salt_pile((salt_at.x, salt_at.y, salt_at.z - 0.05), 1.15 * salt ** 0.5, 0.9 * salt, seed=4)
    # yard props, kept clear of the fence (>= 1.6 m from the rail line) and of each other
    for (bx, by, rzb) in ((-29.0, 9.5, 0.4), (-30.2, 10.6, 1.2)):
        if abs(_pen_d(bx, by)) > 1.6: asset("dl_ph_models/wooden_barrels_01", (bx, by, gz(bx, by)), rzb, 1.1)
    asset("dl_ph_models/wooden_crate_01", (-27.6, 11.4, gz(-27.6, 11.4)), 0.2, 0.55)
    bucket((cx_ + 2.2, cy_ - 1.4, gz(cx_ + 2.2, cy_ - 1.4)), 0.3)
    trough((6.5, 12.0, gz(6.5, 12.0)), 0.3)
    asset("dl_ph_models/dead_tree_trunk", (24, -12, gz(24, -12)), 0.8, 4.0)
    asset("dl_ph_models/tree_stump_01", (-18.5, -6.5, gz(-18.5, -6.5)), 1.0, 0.5)
    lantern = None
    if time == "night" and lantern_at:
        lx, ly, ad = lantern_at; lantern = lamp_post(lx, ly, gz, math.radians(ad), True, 70.0)
    rr_ = random.Random(seed + 21)

    def ok(x, y):
        if _pen_d(x, y) < 0.6: return False
        if math.hypot(x - CAMP[0], y - CAMP[1]) < 5: return False
        if math.hypot(x + 34, y - 16) < 9: return False   # the barn
        if cam is not None and math.hypot(x - cam.location.x, y - cam.location.y) < 0.9: return False
        return True

    def outside(r):
        x = r.uniform(-70, 70); y = r.uniform(-25, 80)
        return (x, y) if ok(x, y) else None

    def near(r):
        x = r.uniform(-30, 20); y = r.uniform(-16, 4)
        return (x, y) if ok(x, y) else None
    grass_scatter(1300, outside, gz, gt, (0.3, 0.75), seed=seed + 2, shadow=(time != "campfire"))
    grass_scatter(1600, near, gz, gt, (0.18, 0.55), seed=seed + 4, shadow=(time != "campfire"), low=2, wide=0.9)

    def in_pen(r):   # sparse chewed tufts and pebbles inside the pen so the dirt has texture and catches light
        x = r.uniform(-17, 17); y = r.uniform(-3, 23)
        if _pen_d(x, y) > -0.4: return None
        if math.hypot(x - cx_, y - cy_) < 2.6 or (Vector((x, y, 0)) - salt_at).length < 2.2: return None
        if cam is not None and math.hypot(x - cam.location.x, y - cam.location.y) < 1.2: return None
        return (x, y)
    grass_scatter(650, in_pen, gz, gt, (0.12, 0.4), seed=seed + 6, low=2, wide=0.9)
    ground_litter(in_pen, gz, seed=seed + 7, night=night)   # r3: the dark rocks read as poop - straw, sticks, pale pebbles instead
    for (hx, hy, hr_, ly) in ((-13.5, 15.5, 0.4, (3, 2, 1)), (11.5, 4.5, -0.7, (2, 1)), (13.0, 18.0, 1.2, (3, 2))):
        if (Vector((hx, hy, 0)) - Vector((cx_, cy_, 0))).length > 4: F.hay((hx, hy, gz(hx, hy)), hr_, layers=ly, seed=int(hx))
    for k, (hx, hy) in enumerate(((-9.0, 14.0), (8.5, 17.5), (-12.0, 6.0))):   # forked-out hay the herd has been at
        hh = salt_pile((hx, hy, gz(hx, hy) - 0.05), 0.9, 0.35, seed=20 + k, name="hay_heap"); hh.data.materials[0] = P.M_straw("loose_hay")

    def fence_line(r):
        a = r.uniform(0, 6.28); k = 1 + r.uniform(-0.01, 0.04)
        x = CORRAL_C[0] + CORRAL_R[0] * k * math.cos(a); y = CORRAL_C[1] + CORRAL_R[1] * k * math.sin(a)
        if cam is not None and math.hypot(x - cam.location.x, y - cam.location.y) < 2.0: return None
        return (x, y)
    grass_scatter(220, fence_line, gz, gt, (0.4, 0.8), seed=seed + 3)
    trees(10, lambda r: (r.uniform(-90, 90), r.uniform(62, 110)), gz, (7, 11), seed=4, leaf=leaf)
    trees(5, lambda r: (r.choice((-1, 1)) * r.uniform(46, 70), r.uniform(-14, 10)), gz, (6, 9), seed=6, leaf=leaf)

    def far_rock(r):
        x, y = r.uniform(-70, 70), r.uniform(-30, 80)
        return (x, y) if _pen_d(x, y) > 2 and math.hypot(x - CAMP[0], y - CAMP[1]) > 6 and math.hypot(x + 34, y - 16) > 12 else None
    scatter_kit("boulder_01", 12, far_rock, gz, (0.4, 1.2), seed=8)
    fire = None
    if campfire_on:
        fx_, fy_ = CAMP
        fire = campfire((fx_, fy_), gz, 1.0, cam=cam)
        key = empty("fire_key", (fx_, fy_, gz(fx_, fy_) + 0.7))
        smoke((fx_, fy_, gz(fx_, fy_) + 0.9), height=7.0, width=0.9, density=1.3, color="#e8d8c4", lean=(0.35, 0.3))   # r3: toned down
        P.firewood_stack((fx_ - 1.9, fy_ + 1.4, gz(fx_ - 1.9, fy_ + 1.4)), 0.6)
        for (bx, by, rzb) in ((fx_ + 2.1, fy_ + 0.4, 1.6), (fx_ - 2.2, fy_ + 0.3, -1.4)):
            P.bench((bx, by, gz(bx, by)), length=1.3, rot_z=rzb)
        lamp_post(fx_ + 3.0, fy_ + 2.4, gz, math.radians(200), True, 40.0, name="camp_lamp")
        camp_dressing(gz, cam)
    rng = random.Random(seed + 11); cows = []
    if herd_n:
        if cam is not None:
            fw = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)); fw.z = 0; fw.normalize(); cl = Vector((cam.location.x, cam.location.y, 0))
        def clear_of_lens(x, y):   # keep herd extras out of the near view cone so the hero cows read
            if cam is None: return True
            d = Vector((x, y, 0)) - cl; L_ = d.length
            if L_ < 6.0: return False
            return not (L_ < 8.0 and d.normalized().dot(fw) > math.cos(math.radians(34)))   # no half-cows cut by the frame edge
        reg = Region(lambda x, y: _pen_d(x, y) < -1.4 and math.hypot(x - cx_, y - cy_) > 3.2 and (Vector((x, y, 0)) - salt_at).length > 1.6
                     and clear_of_lens(x, y),
                     (-CORRAL_R[0], CORRAL_R[0], CORRAL_C[1] - CORRAL_R[1], CORRAL_C[1] + CORRAL_R[1]))
        face = (lambda x, y: math.atan2(salt_at.y - y, salt_at.x - x) + rng.uniform(-0.3, 0.3)) if herd_mode == "salt" else (lambda x, y: rng.uniform(-math.pi, math.pi))
        pts = pack(reg, herd_n, gz, face, rng, spacing=1.05)
        acts = [("Idle", 10), ("Walk", 6), ("Idle_2", 20), ("Walk", 18), ("Eating", 30), ("Idle_Headlow", 30)] if herd_mode == "salt" else [("Idle", 15), ("Idle_2", 30), ("Walk", 12), ("Idle_Headlow", 30), ("Walk", 4), ("Idle", 50)]
        tg = 1.0 if herd_mode in ("lick", "bellow") else 0.0
        V = [cow_variant(k, a, f, skinny=skinny, tongue=(tg if k % 2 == 0 else 0.4 * tg)) for k, (a, f) in zip(range(6), acts)]
        cows = herd(pts, V, rng)
    if pasture: cows = cows + corral_pasture(gz, gt, leaf, cam, seed, skinny)
    return dict(key=key, gz=gz, sun=s, wagon=wr, bed=bed, tail=tail, lantern=lantern, fire=fire, cows=cows, farm=farm,
                a=dict(salt=salt_at, wagon=Vector((cx_, cy_, 0)), fire=Vector((CAMP[0], CAMP[1], 0))))


def corral_pasture(gz, gt, leaf, cam, seed=1, skinny=1.0):
    """r3c (user on shot 2: "put it out in the pasture... the world is kind of empty"): the land past the pen becomes
    working pasture - paddock fences running off to the hills, a second herd grazing out there, lone shade oaks,
    round hay bales and a water trough, long grass everywhere that isn't trodden"""
    rng = random.Random(seed + 77)
    def free(x, y, pad=1.2):
        if _pen_d(x, y) < pad: return False
        if math.hypot(x + 34, y - 16) < 12 or math.hypot(x - CAMP[0], y - CAMP[1]) < 6: return False
        if cam is not None and math.hypot(x - cam.location.x, y - cam.location.y) < 4: return False
        return True
    # paddock fences: two runs heading north off the pen to the hills, one cross fence, one along the west lane
    runs = [[(-12.0, 22.0 + 4 * k) for k in range(15)], [(13.0, 21.0 + 4 * k) for k in range(15)],
            [(-60.0 + 4 * k, 46.0) for k in range(31)], [(-28.0 - 0.15 * k, -8.0 + 4 * k) for k in range(5)]]
    for i, r_ in enumerate(runs):
        pts = [(x + rng.uniform(-0.12, 0.12), y + rng.uniform(-0.12, 0.12)) for (x, y) in r_ if free(x, y, 0.8)]
        if len(pts) > 2: fence(pts, gz, seed=seed + 40 + i, name="paddock_fence")
    def long_grass(r):
        x = r.uniform(-75, 75); y = r.uniform(18, 95)
        return (x, y) if free(x, y) else None
    grass_scatter(3200, long_grass, gz, ("#4a4a20", "#8a9040", "#d8c870"), (0.35, 0.95), seed=seed + 50)
    def meadow(r):   # the near side too: long meadow grass + wildflower-ish seed heads right up to the lens, not a lawn
        x = r.uniform(-40, 30); y = r.uniform(-24, 2)
        return (x, y) if free(x, y, 0.8) else None
    grass_scatter(5200, meadow, gz, ("#4a4a20", "#8a9040", "#e0cc70"), (0.3, 0.85), seed=seed + 51)
    trees(9, lambda r: (r.uniform(-60, 60), r.uniform(26, 58)), gz, (6, 9), seed=31, leaf=leaf)
    for k in range(9):   # round bales left out in the field
        x, y = rng.uniform(-50, 50), rng.uniform(26, 60)
        if free(x, y, 2): F.hay((x, y, gz(x, y)), rng.uniform(0, 6.28), layers=(1,), seed=300 + k)
    trough((-4.0, 30.0, gz(-4.0, 30.0)), 1.2); trough((24.0, 34.0, gz(24.0, 34.0)), -0.4)
    reg = Region(lambda x, y: free(x, y, 3.0) and abs(x + 12) > 1.5 and abs(x - 13) > 1.5 and abs(y - 46) > 1.5, (-58, 58, 24, 78))
    pts = pack(reg, 46, gz, lambda x, y: rng.uniform(-math.pi, math.pi), rng, spacing=2.6)
    reg2 = Region(lambda x, y: free(x, y, 2.5) and (cam is None or math.hypot(x - cam.location.x, y - cam.location.y) > 9), (-40, 30, -22, 2))
    pts += pack(reg2, 12, gz, lambda x, y: rng.uniform(-math.pi, math.pi), rng, spacing=3.0)   # a few grazing out front too
    V = [cow_variant(40 + k, a, f, skinny=skinny) for k, (a, f) in enumerate((("Eating", 12), ("Idle_Headlow", 22), ("Walk", 9), ("Eating", 34)))]
    return herd(pts, V, rng, name="pasture_herd")


def gate_kick_fx(p, gz, seed=13):
    """r3d (user: "I don't know what the random wood is in front of the gate... you can just have him kick down the gate,
    you don't have to make it blow up"): no splinters, no flying hinge - only a little dust kicked up off the dirt"""
    smoke((p.x - 0.3, -0.2, gz(p.x, -0.2)), height=0.8, width=0.6, density=2.5, color="#ead2a8", lean=(-0.5, -0.2), name="gate_dust")


def river_gz(x, y):
    """gentle bank down to a river bed between y = 5 and 25 (water at z = -0.55)"""
    b = 0.15 * fbm(x, y, 0.06, 3, 4.0)
    if y < 4: return b
    if y < 7: t = (y - 4) / 3; return b * (1 - t) + (-1.5) * (t * t * (3 - 2 * t))
    if y < 23: return -1.5 + 0.2 * fbm(x, y, 0.1, 2, 7.0)
    if y < 27: t = (y - 23) / 4; return -1.5 * (1 - t * t * (3 - 2 * t)) + 0.3 * t + b
    return 0.3 + b + max(0, y - 40) * 0.05


def ripple_water_mat(ripples, z, deep="#1f3c40", shallow="#5a7a6a"):
    """the river water with real ring ripples around every cow in it (user r2: "the water is actually rippling and
    being affected by the cows"): concentric sine rings decaying away from each centre, summed into the bump"""
    m = water_mat(deep=deep, shallow=shallow, rough=0.03, wave=0.3, scale=0.6)
    if not ripples: return m
    nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
    g = N.new("ShaderNodeNewGeometry"); acc = None
    for (x, y, s) in ripples:
        sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; L(g.outputs["Position"], sub.inputs[0]); sub.inputs[1].default_value = (x, y, z)
        msk = N.new("ShaderNodeVectorMath"); msk.operation = "MULTIPLY"; L(sub.outputs[0], msk.inputs[0]); msk.inputs[1].default_value = (1, 1, 0)
        ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(msk.outputs[0], ln.inputs[0])
        k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 2 * math.pi / (0.32 * s); L(ln.outputs["Value"], k.inputs[0])
        sn = N.new("ShaderNodeMath"); sn.operation = "SINE"; L(k.outputs[0], sn.inputs[0])
        dc = N.new("ShaderNodeMath"); dc.operation = "DIVIDE"; L(ln.outputs["Value"], dc.inputs[0]); dc.inputs[1].default_value = -1.6 * s
        ex = N.new("ShaderNodeMath"); ex.operation = "EXPONENT"; L(dc.outputs[0], ex.inputs[0])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(sn.outputs[0], mu.inputs[0]); L(ex.outputs[0], mu.inputs[1])
        if acc is None: acc = mu.outputs[0]
        else:
            ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L(acc, ad.inputs[0]); L(mu.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.04; L(acc, bp.inputs["Height"])
    old = b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].is_linked else None
    if old is not None: L(old, bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def foam_rings(x, y, z, s=1.0, seed=1, name="foam"):
    """white churned rings on the surface around a cow standing / splashing in the water"""
    rng = random.Random(seed)
    m = bpy.data.materials.get("foam_ring")
    if m is None:
        m = bpy.data.materials.new("foam_ring"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; b = N["Principled BSDF"]
        b.inputs["Base Color"].default_value = lin("#f4f8f6"); b.inputs["Roughness"].default_value = 0.4; b.inputs["Emission Color"].default_value = lin("#ffffff"); b.inputs["Emission Strength"].default_value = 0.08
        tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 6; L(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.48; mr.inputs["From Max"].default_value = 0.6; L(nz.outputs["Fac"], mr.inputs["Value"]); L(mr.outputs["Result"], b.inputs["Alpha"])
    bm = bmesh.new()
    for (r0, r1) in ((0.55 * s, 0.85 * s), (1.2 * s, 1.32 * s), (1.9 * s, 1.98 * s)):
        seg = 64; a_, b_ = [], []
        for i in range(seg):
            t = 2 * math.pi * i / seg; w = 1 + 0.12 * math.sin(3 * t + seed)
            a_.append(bm.verts.new((x + r0 * w * math.cos(t), y + r0 * w * math.sin(t), z + 0.012))); b_.append(bm.verts.new((x + r1 * w * math.cos(t), y + r1 * w * math.sin(t), z + 0.012)))
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new((a_[i], a_[j], b_[j], b_[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = link(bpy.data.objects.new(name, me)); o.visible_shadow = False; return o


def fish(loc, yaw=0.0, flop=0.5, s=1.0, col="#e07a34", name="fish"):
    """a cartoon goldfish flopping on the mud, lying on its side: a plump teardrop body bent in a C, a big forked tail fan,
    a dorsal fin, a darker back, a big googly eye on the up side, ink outline"""
    x, y, z = loc; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=1.0)
    for v in bm.verts:
        u = v.co.x; taper = 1 - 0.55 * max(0.0, -u) ** 1.3
        v.co = Vector((v.co.x * 0.2 * s, v.co.y * 0.13 * s * taper, v.co.z * 0.06 * s * taper))
        v.co.z += flop * 0.07 * s * (u * u)
    fin = [((-0.16, 0.0), (-0.34, 0.14), (-0.28, 0.0), (-0.34, -0.14)), ((-0.02, 0.11), (0.06, 0.2), (0.1, 0.11)), ((-0.02, -0.11), (0.04, -0.16), (0.08, -0.11))]
    for poly in fin:
        vs = [bm.verts.new((px * s, py * s, flop * 0.07 * s * (px / 0.2) ** 2)) for (px, py) in poly]; bm.faces.new(vs)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    me.materials.append(flat_mat("fish_" + col, col, 0.2, coat=0.9))
    o = link(bpy.data.objects.new(name, me)); o.location = (x, y, z + 0.06 * s); o.rotation_euler = (0, 0, yaw)
    TC.add_ink(o, 0.006 * s)
    for (ex, ey, er, c) in ((0.1, 0.035, 0.04, "#fbfaf6"), (0.112, 0.04, 0.02, "#141014")):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=er * s, location=(ex * s, ey * s, (0.05 + flop * 0.02) * s)); e = bpy.context.active_object; e.parent = o
        e.data.materials.append(flat_mat("fish_eye_" + c, c, 0.3))
    return o


def cracked_bed(gz, x0, x1, y0, y1, res=0.25):
    """dried river mud: a skin over the bed with dark Voronoi crack lines and slightly lighter, curled plate tops"""
    nx, ny = int((x1 - x0) / res), int((y1 - y0) / res); bm = bmesh.new(); rows = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny; row.append(bm.verts.new((x, y, gz(x, y) + 0.012)))
        rows.append(row)
    for j in range(ny):
        for i in range(nx): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    me = bpy.data.meshes.new("cracks"); bm.to_mesh(me); bm.free(); me.shade_smooth()
    m = bpy.data.materials.new("cracks"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1.6
    vo.inputs["Randomness"].default_value = 0.9; Lk(tc.outputs["Object"], vo.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0; nz.inputs["Detail"].default_value = 4; Lk(tc.outputs["Object"], nz.inputs["Vector"])
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; Lk(nz.outputs["Fac"], ad.inputs[0]); ad.inputs[1].default_value = 0.025; Lk(vo.outputs["Distance"], ad.inputs[2])
    cr = N.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.02; cr.inputs["From Max"].default_value = 0.04; Lk(ad.outputs[0], cr.inputs["Value"])
    iv = N.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1.0; Lk(cr.outputs["Result"], iv.inputs[1])   # 1 in the crack
    b.inputs["Base Color"].default_value = lin("#1e1610"); b.inputs["Roughness"].default_value = 0.9
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); Lk(iv.outputs[0], ms.inputs[0]); Lk(tr.outputs[0], ms.inputs[1]); Lk(b.outputs[0], ms.inputs[2])
    Lk(ms.outputs[0], N["Material Output"].inputs["Surface"])
    me.materials.append(m); o = link(bpy.data.objects.new("cracks", me)); o.visible_shadow = False
    return o


def build_river(time="dawn", gate_open=0.0, herd_n=40, herd_mode="wait", seed=2, cam=None, bloat=0.0, drinkers=0, herd_ymax=9.0,
                water=1.0, ripples=None, fish_n=0, extras_far=True, fill=0.0, gate_fall=0.0, kick_at=None, far_bank=True):
    """S4/S5 r2: dawn cloud sky, the river drains as the cows drink (water 1 -> 0.4 -> 0: cartoon logic, the river runs
    dry), ripples + foam around the cows in the water, fish flopping on the exposed bed, a barn/windmill on the far bank"""
    gz = river_gz
    # r3d (user: "the sky is completely one color and blank... make it a dawn sky, or add some clouds"): a partly cloudy sky
    # painted to dawn (warm horizon, peach band, blue overhead), its own sun turned to sit exactly where the one sun lamp is
    sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 1.0, sky_only=(1.05, 1.0), sun_az=-72, sat=1.3, grad=("#ffa868", "#ffd2a8", "#8ea4dc"))
    SA = sky_sun_az(-72); s = sun(SA, 15.0, 9.5, "#ffc078", angle=KEY_ANGLE); key = key_from_sun(s)   # r3d: the lamp sits where the sky's sun glows
    bpy.context.scene.view_settings.exposure = 0.35
    fill = max(fill, 3.8)   # r3d soft-light pass: was 2.2 - the shadow side went near black
    haze((0, 0, 12), (300, 300, 24), 0.0006, "#ffe0b0", 0.75)   # r3d: was 0.0014 - it washed the whole sky out to one flat colour
    # r3d (user: "the shadows are going in both directions... it's all supposed to be from one light source"): the old
    # "front_fill" sun from the OPPOSITE side (az 108) cast shadows back toward the lens. It stays for the look (it lifts the
    # backlit herd) but casts NO shadows now - one shadow direction, from the one sun
    if fill: sun(SA + 180.0, 22.0, min(fill, 0.45 * 9.5), "#ffd2a8", angle=55.0, name="front_fill")   # from the lens side, broad + weak   # r3d: a broad ambient fill - only a faint, diffuse shadow, never a crisp second sun
    if water > 0.5: mist((0, 14, -0.5), (120, 40, 1.6), 0.025, 1.1, color="#ffffff", scale=0.06, aniso=0.6)
    hc = "#e8b890"
    bedc = "#5a4a3a" if water > 0.05 else "#7a6448"
    gm = ground_mat("river_ground", [("sparse_grass", "#8a8a46", 3.5, 0.6), ("brown_mud_dry", "#6a5440", 3.0, 0.7), ("rocky_trail", bedc, 2.5, 0.7)], haze_col=hc, haze_d=(120, 900, 0.85))
    if water < 0.95:   # the drained bed is wet mud: glossy where the water just was
        b = gm.node_tree.nodes["Principled BSDF"]; rr = b.inputs["Roughness"].links[0].from_node
        rr.inputs["To Min"].default_value = 0.15 if water > 0.05 else 0.35; rr.inputs["To Max"].default_value = 0.6
    ground("ground", (260, 200), (300, 220), gz, gm, {"g1": lambda x, y: 1.0 if (y < 0 or 3 < y < 27) else max(0, 1 - abs(x) / 4) * (1 if -2 < y < 3 else 0),
                                                    "g2": lambda x, y: 1.0 if 5.5 < y < 24.5 else 0.0}, center=(0, 20))
    hm = ground_mat("hills", [("forest_ground_04", "#7a7a46", 8, 0.4)], haze_col=hc, haze_d=(120, 1400, 0.93))
    hill_ring("hills", 0, 20, 125, 900, 120, hm, seed=3.0)
    zt = -0.55 - (1.0 - water) * 0.85
    if water > 0.02:
        wm = ripple_water_mat(ripples or [], zt)
        water_box("river", -130, 130, 4.8, 25.2, zt, 1.2, wm, res=(260, 40), wav=0.025 * water)
        for k, (x_, y_, s_) in enumerate(ripples or []): foam_rings(x_, y_, zt, s_, seed=k, name="foam%d" % k)
    else:   # dry: the bed cracks into cartoon mud plates, a few shrinking puddles in the lowest spots
        cracked_bed(gz, -40, 40, 5.6, 24.4)
        pm = water_mat(deep="#3a3a2a", shallow="#6a6a50", rough=0.02, wave=0.1, scale=2.0)
        rng_ = random.Random(5)
        for k, (px, py, r_) in enumerate([(-1.6, 10.4, 0.9), (2.2, 9.2, 0.7), (0.5, 11.6, 0.6)] + [(rng_.uniform(-14, 14), rng_.uniform(9, 20), rng_.uniform(0.6, 1.6)) for _ in range(7)]):
            bpy.ops.mesh.primitive_circle_add(vertices=40, radius=r_, fill_type="NGON", location=(px, py, gz(px, py) + 0.03)); pd = bpy.context.active_object
            pd.scale = (1.0, rng_.uniform(0.5, 0.8), 1); pd.data.materials.append(pm)
    rng_f = random.Random(9)
    for k in range(fish_n):
        fx_, fy_ = rng_f.uniform(-6, 6), rng_f.uniform(7.0, 12.0); fz = gz(fx_, fy_) if water < 0.05 else max(gz(fx_, fy_), zt)
        if water >= 0.05 and gz(fx_, fy_) < zt - 0.02: fz = zt + rng_f.uniform(0.2, 0.7)   # leaping out of the low water
        fish((fx_, fy_, fz), rng_f.uniform(0, 6.28), rng_f.uniform(-1, 1), 1.0 + 0.4 * rng_f.random(), rng_f.choice(["#e07a34", "#e8a03a", "#d85a3a"]), name="fish%d" % k)
    # fence along y = 0 with the gate at x = 0
    fence([(-60 + 4 * k, 0.0) for k in range(15)] + [(-2.0, 0.0)], gz, seed=seed)
    fence([(2.0, 0.0)] + [(4 + 4 * k, 0.0) for k in range(15)], gz, seed=seed + 1)
    gate((0, 0), 4.0, gate_open, gz, fall=gate_fall)
    if kick_at: gate_kick_fx(Vector(kick_at), gz)
    # the ranch beyond the far bank + a plank footbridge downstream: the frame is never empty
    F.barn((-30.0, 46.0, gz(-30, 46) - 0.1), math.radians(-160)); F.silo((-41.0, 52.0, gz(-41, 52) - 0.1))
    F.windmill((26.0, 40.0, gz(26, 40) - 0.05), math.radians(170), spin=1.1); F.water_tower((48.0, 58.0, gz(48, 58)), 0.3)
    F.farmhouse((8.0, 56.0, gz(8, 56)), math.radians(180)); F.hay((-18.0, 36.0, gz(-18, 36)), 0.6)
    F.barn((-34.0, -34.0, gz(-34, -34) - 0.1), math.radians(20), s=0.9, name="barn_near")
    bmb = P.MB()
    for k in range(26):
        P.box(bmb, (24.0, 4.0 + k * 0.85, 0.35), (2.4, 0.8, 0.09), bevel=0.01, grain=0, mi=0, mi_end=1, jitter=0.01, seed=k)
    for k in range(7):
        for sx in (-1, 1): P.tube(bmb, (24.0 + sx * 1.1, 4.0 + k * 3.6, -1.6), (24.0 + sx * 1.1, 4.0 + k * 3.6, 1.2), 0.1, segs=8)
    for sx in (-1, 1): P.box(bmb, (24.0 + sx * 1.15, 15.0, 1.15), (0.08, 22.2, 0.1), grain=1)
    bmb.build("footbridge", [M_plank("#7a5a40", "bridge_wood"), P.endgrain_mat("bridge_end")], None, sharp=40)
    scatter_kit("boulder_01", 26, lambda r: (r.uniform(-80, 80), r.choice((r.uniform(3.5, 5.5), r.uniform(24.5, 27)))), gz, (0.3, 1.2), seed=5)
    scatter_kit("rock_07", 60, lambda r: (r.uniform(-30, 30), r.uniform(4, 26) if water < 0.95 else r.choice((r.uniform(4, 6), r.uniform(24, 26.5)))), gz, (0.1, 0.45), seed=6)
    gt = ("#2a3018", "#7a7a38", "#f0c070")

    def banks(r):
        x = r.uniform(-90, 90); y = r.choice((r.uniform(1.5, 5.0), r.uniform(25, 60), r.uniform(-50, -1)))
        if abs(x) < 3 and -3 < y < 3: return None
        if abs(x - 24) < 2 and 2 < y < 28: return None
        if cam is not None and (Vector((x, y)) - Vector((cam.location.x, cam.location.y))).length < 2.5: return None
        return (x, y)
    grass_scatter(1500, banks, gz, gt, (0.35, 0.9), seed=7)
    trees(16, lambda r: (r.uniform(-100, 100), r.uniform(-75, -25)), gz, (7, 12), seed=8, leaf="#9aa060")
    trees(10, lambda r: (r.uniform(-100, 100), r.uniform(30, 70)) if True else None, gz, (7, 12), seed=9, leaf="#9aa060")
    motes((0, 0, 2.5), (30, 20, 5), 1400, "#ffe6b8", seed=4, emit=0.8)
    if far_bank:   # r3e (user: "maybe on the opposite side of the bank, add something"): the far bank is lived in - a wagon,
        # a washing line, hay, a few cows drinking at the edge (the anim shots add the people working there)
        wagon((-22.5, 33.2, gz(-22.5, 33.2)), math.radians(200), load=0.0, name="wagon_far")
        laundry_line((-30.5, 31.0), (-26.0, 33.4), gz, name="laundry_far")
        F.hay((-34.5, 33.5, gz(-34.5, 33.5)), 0.4, s=0.7); F.hay((-15.5, 32.5, gz(-15.5, 32.5)), 2.0, s=0.55)
        rf = random.Random(seed + 41)
        Vf = [cow_variant(30 + k, "Idle_Headlow", fr_, skinny=0.0) for k, fr_ in ((0, 6), (1, 31))]
        herd([(x_, y_, gz(x_, y_), math.radians(-90 + rf.uniform(-25, 25))) for (x_, y_) in ((-41.0, 27.2), (-37.5, 27.6), (-33.0, 27.0))], Vf, rf, name="herd_far")
    rng = random.Random(seed + 3); cows = []
    if herd_n:
        if herd_mode == "wait":   # crowding the gate from the corral side
            reg = Region(lambda x, y: y < -1.6 and abs(x) < 22 + y * 0.3 and not (cam and math.hypot(x - cam.location.x, y - cam.location.y) < 3), (-22, 22, -30, -1.6))
            face = lambda x, y: math.atan2(0 - y, 0 - x) * 0.6 + math.pi / 2 * 0.4
        else:   # charging into the water / drinking along the near bank
            reg = Region(lambda x, y: (-1 < y < herd_ymax) and abs(x) < 30 and not (cam and math.hypot(x - cam.location.x, y - cam.location.y) < 3), (-30, 30, -1, herd_ymax))
            face = lambda x, y: math.pi / 2 + rng.uniform(-0.3, 0.3)
        pts = pack(reg, herd_n, lambda x, y: max(gz(x, y), zt - 0.65), face, rng, spacing=1.0)
        acts = [("Idle", 10), ("Walk", 6), ("Idle_2", 20), ("Gallop", 4)] if herd_mode == "wait" else [("Gallop", 3), ("Gallop", 9), ("Idle_Headlow", 40), ("Walk", 10)]
        V = [cow_variant(k, a, f, bloat=bloat, skinny=(1.0 if bloat < 0.1 else 0.0)) for k, (a, f) in zip(range(4), acts)]
        cows = herd(pts, V, rng)
    return dict(key=key, gz=gz, sun=s, cows=cows, a=dict(gate=Vector((0, 0, 0)), water_z=zt))


def market_gz(x, y): return 0.05 * fbm(x, y, 0.08, 2, 5.0) + max(0, math.hypot(x, y) - 90) * 0.04


# ============================================================== money (user r2: "giving the dude a ton of money")
def money_bag(loc, s=1.0, rot_z=0.0, seed=1, name="moneybag"):
    """a fat burlap money sack, cinched neck with a rope tie, a stencilled $ on its belly, ink outline"""
    x, y, z = loc; rng = random.Random(seed); mb = P.MB()
    prof = [(0.0, 0.0), (0.2, 0.0), (0.3, 0.06), (0.34, 0.2), (0.31, 0.34), (0.2, 0.44), (0.09, 0.5), (0.07, 0.53), (0.11, 0.58), (0.14, 0.64), (0.08, 0.66), (0.0, 0.66)]
    ph = rng.uniform(0, 6.28)
    def disp(a, i, r, z):
        zz = z / s if s else z
        neck = math.exp(-((zz - 0.53) / 0.09) ** 2)
        lump = 0.06 * noise.noise(Vector((math.cos(a) * 2.2 + seed, math.sin(a) * 2.2, zz * 4))) * (1 - neck)
        fold = 0.22 * neck * math.sin(a * 11 + ph)
        return r * (1 + lump + fold), z
    P.lathe(mb, [(r_ * s, z_ * s) for (r_, z_) in prof], 44, disp=disp)
    o = mb.build(name, [P.tex_mat("sack_burlap", "hessian_380", "#b89462", size=0.07, contrast=1.0, rough=0.97, bump=1.0, mottle=0.45, mottle_scale=6.0,
                                  seams=(0.5, 0, 0.6))], None, sharp=0)
    o.location = (x, y, z); o.rotation_euler = (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rot_z)
    TC.add_ink(o, 0.008 * s)
    mt = bpy.data.materials.get("sack_dollar") or image_mat("sack_dollar", os.path.join(TEX, "sack_dollar.png"), 0.9, alpha=True)
    dl = plane(name + "_mark", 0.28 * s, 0.28 * s, mt, (0, -0.336 * s, 0.21 * s), (0, 0, 0)); dl.parent = o
    rp = P.MB(); P.lathe(rp, [(0.085 * s, 0.505 * s), (0.105 * s, 0.53 * s), (0.085 * s, 0.555 * s)], 24); rp.build(name + "_tie", [P.rope_mat("bag_rope", r=0.012)], o)
    tl = P.MB(); P.sweep(tl, [(0.1 * s, 0, 0.53 * s), (0.16 * s, -0.04 * s, 0.47 * s), (0.18 * s, -0.06 * s, 0.38 * s)], 0.012 * s, segs=6); tl.build(name + "_tail", [P.rope_mat("bag_rope", r=0.012)], o)
    return o


def bill_mat():
    return bpy.data.materials.get("bill") or image_mat("bill", os.path.join(TEX, "bill.png"), 0.7)


def bill_stack(loc, rot_z=0.0, n=1, name="bills"):
    """banded bricks of bills: a green brick (printed top) with a paper band"""
    x, y, z = loc; out = []
    for k in range(n):
        mb = P.MB(); P.box(mb, (0, 0, 0.03), (0.32, 0.14, 0.06), bevel=0.004)
        o = mb.build(name, [flat_mat("bill_edge", "#c8d8b8", 0.8)], None); o.location = (x, y, z + k * 0.062); o.rotation_euler.z = rot_z + random.Random(k).uniform(-0.1, 0.1)
        tp = plane(name + "_top", 0.32, 0.14, bill_mat(), (0, 0, 0.0605), (-math.pi / 2, 0, 0)); tp.parent = o
        bd = P.MB(); P.box(bd, (0, 0, 0.03), (0.06, 0.145, 0.064)); bd.build(name + "_band", [flat_mat("bill_band", "#e8dcb0", 0.6)], o)
        out.append(o)
    return out


def flying_bills(center, spread, n, seed=3, name="flybill"):
    """bills fluttering through the air: bent planes, random spin"""
    rng = random.Random(seed); cx, cy, cz = center; m = bill_mat()
    for k in range(n):
        p = (cx + rng.gauss(0, spread[0]), cy + rng.gauss(0, spread[1]), cz + abs(rng.gauss(0, spread[2])))
        me = bpy.data.meshes.new(name); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=6, y_segments=2, size=0.5)
        bend = rng.uniform(-0.25, 0.25)
        for v in bm.verts: v.co = Vector((v.co.x * 0.31, v.co.y * 0.13, bend * (v.co.x * 2) ** 2 * 0.1))
        uvl = bm.loops.layers.uv.new()
        for f in bm.faces:
            for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.31 + 0.5, l.vert.co.y / 0.13 + 0.5)
        bm.to_mesh(me); bm.free(); me.materials.append(m)
        o = link(bpy.data.objects.new(name, me)); o.location = p; o.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))


def money_pile(c, n_bags=10, n_stacks=8, seed=2, spread=1.0, name="money"):
    """a heap of fat sacks with brick stacks tumbling off it"""
    rng = random.Random(seed); x, y, z = c; out = []
    for k in range(n_bags):
        a = rng.uniform(0, 6.28); r = spread * math.sqrt(rng.random()) * 0.8; lay = 0 if r > 0.45 * spread else (1 if k % 3 == 0 else 0)
        out.append(money_bag((x + r * math.cos(a), y + r * math.sin(a), z + lay * 0.45), rng.uniform(0.85, 1.3), rng.uniform(0, 6.28), seed + k, name + "_bag"))
    for k in range(n_stacks):
        a = rng.uniform(0, 6.28); r = spread * (0.7 + 0.5 * rng.random())
        bill_stack((x + r * math.cos(a), y + r * math.sin(a), z), rng.uniform(0, 6.28), rng.randint(1, 4), name + "_brick")
    return out


# ============================================================== the scale breaking (user r2: "it would be funny if they broke the scale")
def scale_break(sc_, gz, seed=4):
    """the platform scale gives up: deck planks snapped up in a V, coil springs and bolts flying, dial glass shattering,
    the needle bent right round past the stop, a puff of dust and sparks"""
    rng = random.Random(seed); root = sc_["root"]; base = root.matrix_world.translation
    deck = bpy.data.objects.get("scale_deck")
    if deck:   # sag the middle of the deck: the cows crushed it
        for v in deck.data.vertices:
            u = v.co.x / 2.2
            if abs(v.co.y) < 1.35 and abs(u) < 0.9: v.co.z -= 0.32 * (1 - u * u) ** 1.5
    wood = M_plank("#9a7a56", "scale_deck")
    for k in range(7):   # snapped planks kicked up
        mb = P.MB(); L_ = rng.uniform(0.9, 1.7)
        P.box(mb, (0, 0, 0), (0.21, L_, 0.06), bevel=0.006, grain=1, mi=0, mi_end=0, jitter=0.01, seed=k)
        o = mb.build("snapped", [wood], None, sharp=40)
        o.location = base + Vector((rng.uniform(-1.4, 1.4), rng.uniform(-1.2, 1.2), rng.uniform(0.5, 2.6)))
        o.rotation_euler = (rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), rng.uniform(0, 6.28)); TC.add_ink(o, 0.008)
    iron = P.iron_mat("spring_steel", color="#8a8a90", rust_amt=0.15)
    for k in range(5):   # coil springs boinging out
        mb = P.MB(); pts = []
        for i in range(120):
            t = i / 119; a = t * 2 * math.pi * 7; pts.append((0.09 * math.cos(a), 0.09 * math.sin(a), t * 0.55))
        P.sweep(mb, pts, 0.012, segs=6)
        o = mb.build("spring", [iron], None, sharp=0)
        o.location = base + Vector((rng.uniform(-1.6, 1.6), rng.uniform(-1.4, 1.4), rng.uniform(0.6, 3.2)))
        o.rotation_euler = (rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4), rng.uniform(0, 6.28)); TC.add_ink(o, 0.006)
    grains("bolts", lambda r: (base.x + r.gauss(0, 1.2), base.y + r.gauss(0, 1.0), base.z + 0.6 + abs(r.gauss(0, 1.4))), 40, (0.02, 0.035), 7, P.iron_mat("bolt_iron", rust_amt=0.5))
    # dial: glass shards bursting off the face, the needle wrapped past the stop
    dc = sc_["dial"]; gm = bpy.data.materials.get("shard_glass")
    if gm is None:
        gm = bpy.data.materials.new("shard_glass"); gm.use_nodes = True; b = gm.node_tree.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.02; b.inputs["Transmission Weight"].default_value = 0.9; b.inputs["IOR"].default_value = 1.5; b.inputs["Coat Weight"].default_value = 1.0
    for k in range(34):
        me = bpy.data.meshes.new("shard"); r_ = rng.uniform(0.03, 0.11)
        me.from_pydata([(0, 0, 0), (r_, rng.uniform(-r_, r_) * 0.4, 0), (rng.uniform(0, r_), r_ * rng.uniform(0.6, 1.2), 0)], [], [(0, 1, 2)]); me.materials.append(gm)
        o = link(bpy.data.objects.new("shard", me)); o.location = dc + Vector((rng.uniform(0.05, 1.3), rng.gauss(0, 0.7), rng.gauss(0, 0.6)))
        o.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
    nd = sc_.get("needle")
    if nd: nd.rotation_euler = Euler((0, -math.radians(-72), math.pi / 2), "ZYX")   # slammed past the 2000 stop
    cm_ = bpy.data.materials.get("dial_crack") or image_mat("dial_crack", os.path.join(TEX, "dial_crack.png"), 0.05, alpha=True, coat=1.0)
    ck = plane("dial_crack", 1.5, 1.5, cm_, (dc.x + 0.012, dc.y, dc.z), (0, 0, math.pi / 2)); ck.visible_shadow = False   # the shattered dial glass
    sm = flat_mat("spark", "#ffc060", emit=14.0)
    grains("scale_sparks", lambda r: (dc.x + 0.3 + abs(r.gauss(0, 0.5)), dc.y + r.gauss(0, 0.5), dc.z + r.gauss(0, 0.45)), 90, (0.006, 0.014), 12, sm).visible_shadow = False
    mist((base.x, base.y, base.z + 0.6), (6.0, 4.5, 2.6), 0.6, 2.2, color="#e8d8c0", scale=0.8, aniso=0.4, name="scale_dust")


def build_market(needle=1000.0, herd_n=0, seed=3, cam=None, crowd=True, broken=False, money=None, cows_run=False):
    """S6 r2: cloud sky, a busier yard (wagons, hay, a water tower, a windmill behind the shops), the scale can break,
    and the money pile for the payoff"""
    gz = market_gz
    sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 1.0, sky_only=(1.0, 0.85), sun_az=-35, sat=1.35)
    s = sun(sky_sun_az(-35), 24, 7.5, "#ffeccc", angle=KEY_ANGLE); key = key_from_sun(s); bounce_fill(s, 0.4, "#fff0dc")   # r3d: the lamp sits where the sky's sun glows   # r3b: a lower sun so the yard's ruts and clods cast shadows
    haze((0, 0, 12), (300, 300, 24), 0.0006, "#fff4e4", 0.6)
    hc = "#c8d4e4"
    gm = ground_mat("yard", [("dry_ground_01", "#a08868", 4.0, 0.7), ("raked_dirt", "#8a7458", 3.0, 0.7), ("gravel_road", "#9a8a78", 3.0, 0.6)], haze_col=hc, haze_d=(120, 900, 0.8))
    ground("ground", (260, 260), (240, 240), gz, gm, {"g1": lambda x, y: max(0, 1 - abs(y - 7) / 3.5), "g2": lambda x, y: 1.0 if (abs(x) < 4 and abs(y) < 3) else 0.0})
    gz = yard_detail_ground(gm, gz)   # r3b: a finely displaced yard (ruts, prints, clods) over the big ground
    hm = ground_mat("hills", [("forest_ground_04", "#8a8a5a", 8, 0.4)], haze_col=hc, haze_d=(120, 1400, 0.93))
    hill_ring("hills", 0, 0, 130, 900, 110, hm, seed=5.0)
    sc_ = platform_scale((0, 0), needle, gz)
    shops = [("#c8a878", 0), ("#7a8a6a", 1), ("#a8584a", 2), ("#6a7a9a", 3), ("#d8ccb0", 4), ("#8a6a4a", 5)]
    x = -21.0
    for k, (c, si) in enumerate(shops):
        w = [7.0, 6.0, 8.0, 6.5, 7.5, 6.0][k]; h = [4.2, 3.8, 4.6, 4.0, 5.0, 3.6][k]
        facade(x + w / 2, 15.0 + (k % 2) * 0.4, w, h, c, os.path.join(TEX, "shop_%d.png" % si), seed=k, name="shop%d" % k); x += w + 0.6
    F.water_tower((-30.0, 26.0, gz(-30, 26)), 0.4); F.windmill((26.0, 30.0, gz(26, 30)), math.radians(200), spin=0.7)
    F.barn((40.0, 8.0, gz(40, 8) - 0.1), math.radians(-100), name="livery")
    fence([(6.0, -1.6), (6.0, -6), (16, -6), (16, 6), (6.0, 6), (6.0, 1.6)], gz, seed=seed + 5)
    arch_sign((-1.0, -4.6), gz)
    fence([(-9.0, -7), (-18, -7), (-18, 6), (-9.0, 6)], gz, seed=seed + 6)
    trough((-6.0, -4.2, gz(-6.0, -4.2)), 0.1)
    for k, (bx, by) in enumerate(((-4.6, 3.0), (-5.4, 3.6), (8.5, 9.5), (-14, 10.5))):
        asset("barrel_03", (bx, by, gz(bx, by)), k * 0.7, 1.0)
    asset("dl_ph_models/wooden_crate_01", (-3.6, 3.8, gz(-3.6, 3.8)), 0.3, 0.6)
    asset("dl_ph_models/wooden_crate_01", (-3.2, 4.5, gz(-3.2, 4.5)), 0.9, 0.5)
    asset("dl_ph_models/street_lamp_01", (4.5, 9.0, gz(4.5, 9.0)), 0.0, 3.6)
    wagon((-11.0, 9.5, gz(-11, 9.5)), rot_z=math.radians(15), load=0.0, name="yard_wagon")
    F.hay((10.5, 10.5, gz(10.5, 10.5)), 0.2); F.hay((-20.0, 9.0, gz(-20, 9)), 1.2, layers=(2, 1))
    telegraph_line(-40, 60, 22, gz, 30)
    gt = ("#3a3818", "#8a8a48", "#e0d090")
    grass_scatter(500, lambda r: (lambda x, y: (x, y) if (abs(x) > 20 or y > 19 or y < -9) and not (cam and (Vector((x, y)) - Vector(cam.location[:2])).length < 2.5) else None)(r.uniform(-70, 70), r.uniform(-40, 70)), gz, gt, (0.3, 0.7), seed=9)
    scatter_kit("stone_01", 90, lambda r: (lambda x, y: (x, y) if not (abs(x) < 3 and abs(y) < 2) and not (cam and (Vector((x, y)) - Vector(cam.location[:2])).length < 1.5) else None)(r.uniform(-14, 14), r.uniform(-9, 9)), gz, (0.03, 0.09), seed=10, tint="#d8cbb4")
    trees(8, lambda r: (r.uniform(-80, 80), r.uniform(28, 60)), gz, (7, 11), seed=10, leaf="#8aa060")
    yard_dressing(gz, cam); yard_life(gz, cam)
    motes((0, 0, 2.5), (24, 16, 5), 900, "#fff4dc", seed=5, emit=0.4)
    if broken: scale_break(sc_, gz)
    if money:
        for (mx_, my_, nb, ns) in money: money_pile((mx_, my_, gz(mx_, my_)), nb, ns, seed=int(mx_ * 7 + my_ * 3) % 97, spread=0.9)
    rng = random.Random(seed); cows = []
    if herd_n:
        reg = Region(lambda x, y: 6.6 < x < 15.4 and -5.4 < y < 5.4, (6.6, 15.4, -5.4, 5.4))
        pts = pack(reg, herd_n, gz, lambda x, y: math.pi + rng.uniform(-0.4, 0.4), rng, spacing=1.0)
        V = [cow_variant(k, a, f, bloat=1.0) for k, (a, f) in zip(range(4), [("Idle", 10), ("Walk", 8), ("Idle_2", 20), ("Walk", 14)])]
        cows = herd(pts, V, rng)
    return dict(key=key, gz=gz, sun=s, scale=sc_, cows=cows, a=dict(dial=sc_["dial"], deck=sc_["deck"], sign=sc_["sign"]))


# ============================================================== r3: saloon-yard + road dressing
HORSE_GLB = os.path.join(A, "dl_horse", "quaternius_horse.glb")
HORSE_YAW = 0.0   # added to rot_z so rot_z means "the horse faces +X rotated by rot_z" (set from a test render)


def horse(loc, rot_z=0.0, action="Idle_Eating", frame=1, height=1.95, name="horse", tint=None, live=True):
    """the approved free Quaternius horse (glTF, rigged): imported per horse so each plays its own action at its own
    phase (NLA strip, repeating: never frozen in a clip). tint multiplies the atlas colours (bay / chestnut / grey)."""
    before = set(bpy.data.objects); acts0 = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=HORSE_GLB)
    new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if o.type == "MESH" and o.name.startswith("Icosphere"): bpy.data.objects.remove(o, do_unlink=True); new.remove(o)
    top = [o for o in new if o.parent is None][0]
    arm = [o for o in new if o.type == "ARMATURE"][0]; mesh = [o for o in new if o.type == "MESH"][0]
    root = P._root(name, loc, rot_z + HORSE_YAW); top.parent = root
    bpy.context.view_layer.update()
    zs = [(mesh.matrix_world @ v.co).z for v in mesh.data.vertices]; s = height / (max(zs) - min(zs))
    root.scale = (s, s, s)
    bpy.context.view_layer.update()
    zmin = min((mesh.matrix_world @ v.co).z for v in mesh.data.vertices); root.location.z += loc[2] - zmin
    for o in new:
        if o.type == "MESH": o.visible_shadow = True
    if tint:
        for ms in mesh.material_slots:
            m = ms.material.copy(); ms.material = m; nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
            if b and b.inputs["Base Color"].links:
                src = b.inputs["Base Color"].links[0].from_socket
                mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
                nt.links.new(src, [x for x in mx.inputs if x.identifier == "A_Color"][0]); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = lin(tint)
                nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    ac = [a for a in bpy.data.actions if a not in acts0 and a.name.endswith("|" + action)]
    ad = arm.animation_data or arm.animation_data_create()
    if ac:
        ac = ac[0]; ad.action = None
        for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
        tr = ad.nla_tracks.new(); st = tr.strips.new("p", 1, ac); st.repeat = 30; st.frame_start = 1 - frame
    for a in [a for a in bpy.data.actions if a not in acts0 and not (ac and a == ac)]:
        if a.users == 0: bpy.data.actions.remove(a)
    return root


def hitch_rail(x0, x1, y, gz, name="hitch"):
    mb = P.MB(); r = random.Random(int(x0 * 7))
    for x in (x0, (x0 + x1) / 2, x1):
        P.box(mb, (x, y, 0.55 + gz(x, y) - 0.1), (0.13, 0.13, 1.3), bevel=0.012, grain=2, mi=0, mi_end=1, jitter=0.006, seed=int(x * 3))
    P.box(mb, ((x0 + x1) / 2, y, 1.12 + gz((x0 + x1) / 2, y)), (x1 - x0 + 0.3, 0.1, 0.1), M=Matrix.Rotation(r.uniform(-0.015, 0.015), 4, "Y"), bevel=0.01, grain=0, mi=0, mi_end=1)
    mb.build(name, [M_plank("#7a5a40", "hitch_wood"), P.endgrain_mat("hitch_end")], None, sharp=40)
    rp = P.MB()   # reins looped over the rail
    for x in (x0 + 1.0, x1 - 1.2):
        pts = [Vector((x + 0.25 * math.sin(t * math.pi * 2), y - 0.06 - 0.05 * math.cos(t * math.pi * 2), 1.12 + gz(x, y) - 0.3 * math.sin(t * math.pi))) for t in [i / 16 for i in range(17)]]
        P.sweep(rp, pts, 0.01, segs=5)
    rp.build(name + "_reins", [flat_mat("rein_leather", "#3a2418", 0.5)], None)


def well(loc, gz):
    """a stone well: a fieldstone drum, two posts, a little shingle roof, a crank and a bucket on its rope"""
    x, y = loc; z = gz(x, y); root = P._root("well", (x, y, z), 0.3)
    st = P.MB(); P.lathe(st, [(0.0, 0.0), (0.82, 0.0), (0.86, 0.5), (0.82, 0.85), (0.66, 0.85), (0.62, 0.1), (0.0, 0.1)], 28, M=Matrix.Identity(4))
    st.build("well_drum", [P.tex_mat("well_stone", "castle_brick_01", "#a89a88", size=0.5, contrast=0.9, proj="BOX", rough=0.9, bump=0.8)], root, sharp=40)
    wd = P.MB()
    for sx in (-1, 1): P.box(wd, (sx * 0.78, 0, 1.3), (0.12, 0.12, 1.7), bevel=0.01, grain=2, mi=0, mi_end=1)
    P.box(wd, (0, 0, 1.75), (1.7, 0.09, 0.09), grain=0, mi=0, mi_end=1)
    for sd in (-1, 1): P.box(wd, (0, sd * 0.36, 2.28), (1.95, 0.85, 0.05), M=Matrix.Rotation(sd * 0.75, 4, "X"), bevel=0.01, grain=0, mi=0, mi_end=1)
    P.box(wd, (0.95, 0, 1.75), (0.05, 0.05, 0.3), grain=2); P.box(wd, (1.0, 0, 1.62), (0.12, 0.04, 0.04), grain=0)
    wd.build("well_wood", [M_plank("#6a4e38", "well_wood"), P.endgrain_mat("well_end")], root, sharp=40)
    bk = P.MB(); P.lathe(bk, [(0, 0), (0.13, 0), (0.16, 0.24), (0.15, 0.24), (0.12, 0.02), (0, 0.02)], 16, M=Matrix.Translation((0.25, -0.1, 0.86)))
    bk.build("well_bucket", [M_plank("#7a5a3a", "bucket")], root)
    rp = P.MB(); P.tube(rp, (0.0, 0, 1.73), (0.0, 0, 1.1), 0.012, segs=6); rp.build("well_rope", [P.M_rope("well_rope")] if hasattr(P, "M_rope") else [flat_mat("rope", "#b89a6a", 0.8)], root)
    return root


def rut_strip(pts, gz, w=0.55, name="ruts", col="#3e2e1e", dens=1.0):
    """a beaten wheel track: a soft-edged ribbon of darker packed dirt hugging the ground"""
    P_ = [Vector((p[0], p[1], 0)) for p in pts]; bm = bmesh.new(); prev = None; uvs = []
    dense = []
    for a, b in zip(P_, P_[1:]):
        n = max(1, int((b - a).length / 0.4))
        for i in range(n): dense.append(a.lerp(b, i / n))
    dense.append(P_[-1])
    for i, c in enumerate(dense):
        d = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]).normalized(); sd = Vector((-d.y, d.x, 0))
        row = []
        for u in (-1, -0.5, 0, 0.5, 1):
            p = c + sd * (u * w); row.append(bm.verts.new((p.x, p.y, gz(p.x, p.y) + 0.012)))
        if prev:
            for k in range(4): bm.faces.new((prev[k], prev[k + 1], row[k + 1], row[k]))
        prev = row
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index; uv.data[li].uv = ((vi % 5) / 4.0, 0.0)
    m = bpy.data.materials.get("rut_dirt")
    if not m:
        m = bpy.data.materials.new("rut_dirt"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
        uvn = N.new("ShaderNodeUVMap"); sx = N.new("ShaderNodeSeparateXYZ"); Lk(uvn.outputs["UV"], sx.inputs[0])
        tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 6; Lk(tc.outputs["Object"], nz.inputs["Vector"])
        # alpha: 0 at the strip edges and the middle hump, 1 in the two wheel tracks, broken up by noise
        e = N.new("ShaderNodeMath"); e.operation = "SUBTRACT"; Lk(sx.outputs["X"], e.inputs[0]); e.inputs[1].default_value = 0.5
        ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; Lk(e.outputs[0], ab.inputs[0])
        tr = N.new("ShaderNodeMath"); tr.operation = "SUBTRACT"; Lk(ab.outputs[0], tr.inputs[0]); tr.inputs[1].default_value = 0.27
        ab2 = N.new("ShaderNodeMath"); ab2.operation = "ABSOLUTE"; Lk(tr.outputs[0], ab2.inputs[0])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.2; mr.inputs["From Max"].default_value = 0.04; Lk(ab2.outputs[0], mr.inputs["Value"])
        mn = N.new("ShaderNodeMapRange"); mn.inputs["From Min"].default_value = 0.35; mn.inputs["From Max"].default_value = 0.6; Lk(nz.outputs["Fac"], mn.inputs["Value"])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; Lk(mr.outputs["Result"], mu.inputs[0]); Lk(mn.outputs["Result"], mu.inputs[1])
        mu2 = N.new("ShaderNodeMath"); mu2.operation = "MULTIPLY"; Lk(mu.outputs[0], mu2.inputs[0]); mu2.inputs[1].default_value = dens
        Lk(mu2.outputs[0], b.inputs["Alpha"])
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = lin(col); cr.color_ramp.elements[1].color = lin("#7a6448"); Lk(nz.outputs["Fac"], cr.inputs["Fac"])
        Lk(cr.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
    me.materials.append(m); o = link(bpy.data.objects.new(name, me)); o.visible_shadow = False
    return o


def yard_dressing(gz, cam=None, seed=21):
    """r3 (user: "the saloon yard needs paths, roads, carts, horses... a whole list"): wheel-rutted main street and lanes,
    hitching rails with horses in front of the shops, a hitched wagon and a parked cart, a well, barrels and crates on
    the boardwalks, hay, straw, sticks and pebbles on the dirt"""
    rng = random.Random(seed)
    def clear(x, y, r=2.2): return cam is None or (Vector((x, y)) - Vector(cam.location[:2])).length > r
    rut_strip([(-60, 8.6), (-20, 8.9), (0, 8.4), (20, 8.8), (60, 8.5)], gz, w=1.0, name="main_street")
    rut_strip([(-1.0, -40), (-1.0, -12), (-1.3, -6), (-4.6, -2.6), (-5.2, 2.0), (-3.2, 6.4), (-0.6, 8.6)], gz, w=0.8, name="lane_arch")
    rut_strip([(4.2, 8.6), (4.6, 6.0), (5.2, 2.0)], gz, w=0.7, name="lane_pen", dens=0.7)
    rut_strip([(-16.0, -7.8), (-8.0, -6.4), (-2.0, -5.5), (4.0, -6.0), (9.0, -7.2), (16.0, -9.5)], gz, w=0.8, name="lane_front", dens=0.8)
    rut_strip([(-30, 9.0), (-34, 20.0), (-36, 40.0)], gz, w=0.8, name="lane_tower", dens=0.7)
    hitch_rail(-20.6, -14.6, 11.3, gz, "hitch_w"); hitch_rail(1.2, 7.2, 11.3, gz, "hitch_e")
    for k, (hx, act, fr, tn) in enumerate([(-19.4, "Idle_Eating", 12, None), (-16.0, "Idle", 70, "#9a6a4a"), (2.4, "Idle", 20, "#c8c0b8"), (5.8, "Idle_Eating", 50, "#7a4a32")]):
        if clear(hx, 9.6, 3.0): horse((hx, 9.4, gz(hx, 9.4)), math.radians(90 + rng.uniform(-8, 8)), act, fr, 1.95, name="horse%d" % k, tint=tn)
    # a hitched freight wagon on the main street (front = +X) and its horse in the shafts
    wagon((-27.0, 7.6, gz(-27, 7.6)), rot_z=0.0, load=0.0, name="street_wagon", paint="#3a5a7a")
    horse((-22.6, 7.6, gz(-22.6, 7.6)), 0.0, "Idle", 95, 1.95, name="wagon_horse", tint="#5a3a2a")
    wagon((18.0, 7.2, gz(18, 7.2)), rot_z=math.radians(176), load=0.0, name="street_wagon2", paint="#7a5a2a")
    well((-6.8, 6.6), gz)
    for (bx, by, rz) in ((-6.6, 13.2, 0.3), (-9.0, 13.4, 1.4), (11.8, 13.3, 0.7)):
        asset("barrel_03", (bx, by, gz(bx, by) + 0.15), rz, 1.0)
    asset("dl_ph_models/wooden_barrels_01", (13.6, 13.0, gz(13.6, 13.0) + 0.15), 0.4, 1.2)
    asset("dl_ph_models/wooden_crate_01", (-12.6, 13.3, gz(-12.6, 13.3) + 0.15), 0.2, 0.7)
    asset("dl_ph_models/wooden_crate_01", (-12.0, 13.5, gz(-12.0, 13.5) + 0.85), 0.9, 0.5)
    trough((-3.4, 10.8, gz(-3.4, 10.8)), 0.0, 2.2)
    F.hay((-24.0, 12.6, gz(-24, 12.6)), 0.6, layers=(2, 1))
    def dirt(r):
        x, y = r.uniform(-22, 18), r.uniform(-9, 12)
        if abs(x) < 3.2 and abs(y) < 2.4: return None   # keep the scale deck clean
        if not clear(x, y, 1.6): return None
        if (6.0 < x < 16 and -6 < y < 6): return None
        return (x, y)
    ground_litter(dirt, gz, n_straw=1700, n_sticks=70, n_pebbles=160, seed=seed + 3)
    grass_scatter(500, dirt, gz, ("#5a4a20", "#9a8a48", "#e0cc88"), (0.12, 0.32), seed=seed + 4)   # dry tufts that survive between the tracks
    scatter_kit("stone_01", 90, dirt, gz, (0.07, 0.17), seed=seed + 5, tint="#c8b89c")


def road_dressing(gz, cam=None, seed=31):
    """r3 (user: "the road needs to be more detailed: straw, grass, sticks"): a grassy hump between the wheel ruts,
    tall grass and weeds along both verges, straw blown off the hay wagons, dropped sticks, pale pebbles"""
    def clear(x, y, r=2.2): return cam is None or (Vector((x, y)) - Vector(cam.location[:2])).length > r
    gt = ("#2a3818", "#7a8a40", "#d8d090")
    def hump(r):
        y = r.uniform(-12, 70); x = road_x(y) + r.gauss(0, 0.12)
        return (x, y) if clear(x, y, 1.6) else None
    # r3c (user: "move all that extra grass to the side of the road"): no grass in the road itself - the hump tufts now
    # line the inner verge, the tall grass the outer verge
    def inner(r):
        y = r.uniform(-12, 70); x = road_x(y) + r.choice((-1, 1)) * r.uniform(3.4, 4.0)
        return (x, y) if clear(x, y, 1.6) else None
    grass_scatter(1100, inner, gz, gt, (0.15, 0.38), seed=seed)
    def verge(r):
        y = r.uniform(-14, 90); x = road_x(y) + r.choice((-1, 1)) * r.uniform(3.9, 5.2)
        return (x, y) if clear(x, y, 2.0) else None
    grass_scatter(2400, verge, gz, gt, (0.35, 0.9), seed=seed + 1)
    def road(r):
        y = r.uniform(-12, 60); x = road_x(y) + r.uniform(-3.2, 3.2)
        return (x, y) if clear(x, y, 1.4) else None
    ground_litter(road, gz, n_straw=700, n_sticks=50, n_pebbles=380, seed=seed + 2)
    road_stones(gz)


# ============================================================== r3b: yard v2 (user: "the ground needs more depth and texture
# and more going on, maybe a tumbleweed and birds... more needs to be happening")
YARD_PATHS = [[(-60, 8.6), (-20, 8.9), (0, 8.4), (20, 8.8), (60, 8.5)],
              [(-1.0, -40), (-1.0, -12), (-1.3, -6), (-4.6, -2.6), (-5.2, 2.0), (-3.2, 6.4), (-0.6, 8.6)],
              [(4.2, 8.6), (4.6, 6.0), (5.2, 2.0)],
              [(-16.0, -7.8), (-8.0, -6.4), (-2.0, -5.5), (4.0, -6.0), (9.0, -7.2), (16.0, -9.5)]]   # a cart track across the front of the yard


def _np_noise(X, Y, cell, amp, seed):
    """cheap smooth value noise on a grid (bilinear over a random lattice)"""
    import numpy as np
    r = np.random.default_rng(seed); x0, y0 = X.min(), Y.min()
    gx = int((X.max() - x0) / cell) + 3; gy = int((Y.max() - y0) / cell) + 3; L = r.uniform(-1, 1, (gy, gx))
    u = (X - x0) / cell; v = (Y - y0) / cell; i = np.floor(u).astype(int); j = np.floor(v).astype(int); fu = u - i; fv = v - j
    fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
    return amp * ((L[j, i] * (1 - fu) + L[j, i + 1] * fu) * (1 - fv) + (L[j + 1, i] * (1 - fu) + L[j + 1, i + 1] * fu) * fv)


def _seg_dist(X, Y, pts):
    import numpy as np
    d = np.full(X.shape, 1e9)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        abx, aby = bx - ax, by - ay; t = np.clip(((X - ax) * abx + (Y - ay) * aby) / (abx * abx + aby * aby), 0, 1)
        d = np.minimum(d, np.hypot(X - ax - t * abx, Y - ay - t * aby))
    return d


def yard_detail_ground(gm, gz, rect=(-15.0, 13.0, -12.0, 14.5), step=0.07, seed=5):
    """a fine displaced ground patch over the yard (sits 4 mm over the big ground, relief fades out at its edges):
    deep wheel ruts with berms and a crown along the street and lanes, hoof and boot prints, clods, small undulations"""
    import numpy as np
    x0, x1, y0, y1 = rect; nx = int((x1 - x0) / step); ny = int((y1 - y0) / step)
    xs = np.linspace(x0, x1, nx + 1); ys = np.linspace(y0, y1, ny + 1); X, Y = np.meshgrid(xs, ys)
    rel = _np_noise(X, Y, 1.6, 0.02, seed) + _np_noise(X, Y, 0.45, 0.01, seed + 1) + _np_noise(X, Y, 0.15, 0.004, seed + 2)   # r3b (user: too far, weird shapes): gentler
    for k, pts in enumerate(YARD_PATHS):
        d = _seg_dist(X, Y, pts); hw = 0.72 if k == 0 else 0.62
        rel += -0.055 * np.exp(-((d - hw) / 0.18) ** 2) + 0.014 * np.exp(-((d - hw - 0.3) / 0.14) ** 2) + 0.01 * np.exp(-(d / 0.3) ** 2)
    r = np.random.default_rng(seed + 9)
    def splat(cx, cy, rad, h, rim=0.0):
        i0 = int((cx - x0) / step); j0 = int((cy - y0) / step); k = int(rad * 3 / step) + 1
        ia, ib, ja, jb = max(0, i0 - k), min(nx + 1, i0 + k + 1), max(0, j0 - k), min(ny + 1, j0 + k + 1)
        if ia >= ib or ja >= jb: return
        dd = np.hypot(X[ja:jb, ia:ib] - cx, Y[ja:jb, ia:ib] - cy) / rad
        rel[ja:jb, ia:ib] += h * np.exp(-dd ** 2) + rim * np.exp(-((dd - 1.4) / 0.35) ** 2)
    for k, pts in enumerate(YARD_PATHS):   # hoof prints in pairs down the middle of each track, boot prints at the edges
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L_ = math.hypot(bx - ax, by - ay); n = int(L_ / 0.35)
            for i in range(n):
                t = i / max(1, n); px, py = ax + (bx - ax) * t, ay + (by - ay) * t
                if not (x0 < px < x1 and y0 < py < y1): continue
                nxp, nyp = -(by - ay) / L_, (bx - ax) / L_; off = r.normal(0, 0.18)
                splat(px + nxp * off, py + nyp * off, 0.06, -0.016, 0.004)
                if r.random() < 0.4: s_ = r.choice((-1, 1)) * r.uniform(0.9, 1.3); splat(px + nxp * s_, py + nyp * s_, 0.05, -0.01, 0.003)
    for (hx, hy) in ((-19.4, 9.4), (-16.0, 9.4), (2.4, 9.4), (5.8, 9.4), (-3.4, 10.8), (-6.8, 6.6)):   # churned ground at the rails, trough, well
        for _ in range(18): splat(hx + r.normal(0, 0.7), hy + r.normal(0, 0.6), 0.06, -0.014, 0.004)
    for _ in range(450):   # dried clods
        splat(r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(0.03, 0.07), r.uniform(0.008, 0.02))
    deck = (np.abs(X) < 3.4) & (np.abs(Y) < 2.6); rel[deck] *= 0.2   # the scale deck area stays level
    ex = np.minimum(np.minimum(X - x0, x1 - X), np.minimum(Y - y0, y1 - Y)); rel *= np.clip(ex / 1.5, 0, 1)
    gzv = np.vectorize(gz)(X, Y)
    Z = gzv + rel + 0.004
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    ii, jj = np.meshgrid(np.arange(nx), np.arange(ny)); a = (jj * (nx + 1) + ii).ravel()
    F = np.stack([a, a + 1, a + nx + 2, a + nx + 1], -1)
    me = bpy.data.meshes.new("yard_detail"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4))
    me.update(); me.shade_smooth()
    g1 = np.clip(1 - np.abs(Y - 7) / 3.5, 0, 1).ravel(); g2 = ((np.abs(X) < 4) & (np.abs(Y) < 3)).astype(float).ravel()
    for nm, arr in (("g1", g1), ("g2", g2)):
        at = me.attributes.new(nm, "FLOAT", "POINT"); at.data.foreach_set("value", arr.astype(np.float32))
    me.materials.append(gm); o = link(bpy.data.objects.new("yard_detail", me))
    return lambda x, y: gz(x, y) + 0.004 + (float(rel[min(ny, max(0, int(round((y - y0) / step)))), min(nx, max(0, int(round((x - x0) / step))))]) if (x0 < x < x1 and y0 < y < y1) else 0.0)


def road_detail_ground(gm, gz, yr=(-12.0, 30.0), half=3.7, step=0.025, seed=41):
    """r3c (user 2026-11-29: "move all that extra grass to the side of the road... add a little bit of detail in the actual
    road, maybe add hoof prints, footprints... that actually has depth"): a finely displaced strip over the road - two deep
    wheel ruts with berms and a crowned middle, hundreds of cloven hoof prints from the herd, boot prints along the edges,
    scuffs and clods. Sits 4 mm over the big ground; relief fades out at the verges. Returns the new ground height fn."""
    import numpy as np
    y0, y1 = yr; ny = int((y1 - y0) / step); nx = int(2 * half / step)
    ys = np.linspace(y0, y1, ny + 1); us = np.linspace(-half, half, nx + 1); U, Yg = np.meshgrid(us, ys)
    cx = 6.0 * np.sin(Yg / 140.0); X = cx + U
    rel = _np_noise(X, Yg, 1.4, 0.016, seed) + _np_noise(X, Yg, 0.4, 0.008, seed + 1) + _np_noise(X, Yg, 0.12, 0.004, seed + 2)
    ad = np.abs(U)
    rel += -0.06 * np.exp(-((ad - 0.85) / 0.2) ** 2) + 0.016 * np.exp(-((ad - 1.2) / 0.12) ** 2) + 0.012 * np.exp(-((ad - 0.5) / 0.12) ** 2) + 0.01 * np.exp(-(U / 0.35) ** 2)
    r = np.random.default_rng(seed + 9); mk = np.zeros_like(rel)   # mk: trodden-in mask -> the darker rut texture inside prints
    def splat(u, y, rad, h, rim=0.0, ax=1.0, m=0.0):
        j0 = int((y - y0) / step); i0 = int((u + half) / step); k = int(rad * 3 / step) + 1
        ia, ib, ja, jb = max(0, i0 - k), min(nx + 1, i0 + k + 1), max(0, j0 - k), min(ny + 1, j0 + k + 1)
        if ia >= ib or ja >= jb: return
        dd = np.hypot((U[ja:jb, ia:ib] - u) / ax, Yg[ja:jb, ia:ib] - y) / rad
        rel[ja:jb, ia:ib] += h * np.exp(-dd ** 2) + rim * np.exp(-((dd - 1.4) / 0.35) ** 2)
        if m: mk[ja:jb, ia:ib] = np.maximum(mk[ja:jb, ia:ib], m * np.clip(1.6 - dd * 1.2, 0, 1))
    for _ in range(int((y1 - y0) * 14)):   # cloven hoof prints (cartoon-sized): two half-moons side by side, a rim of pushed-up dirt
        u = r.normal(0, 1.1); y = r.uniform(y0, y1)
        if abs(u) > 2.9: continue
        for sd in (-1, 1): splat(u + sd * 0.05, y, 0.065, -0.055, 0.016, ax=0.6, m=1.0)
    for side in (-1, 1):   # boot prints walking down each edge
        y = y0 + r.uniform(0, 0.5)
        while y < y1:
            for k_ in (0, 1):
                u = side * (2.2 + 0.16 * k_ + r.normal(0, 0.05)); splat(u, y + k_ * 0.42, 0.075, -0.03, 0.008, ax=0.5, m=0.7); splat(u, y + k_ * 0.42 + 0.15, 0.05, -0.026, 0.006, ax=0.65, m=0.7)
            y += r.uniform(0.66, 0.8)
    for _ in range(int((y1 - y0) * 14)):   # clods and scuffs
        splat(r.uniform(-3.2, 3.2), r.uniform(y0, y1), r.uniform(0.025, 0.06), r.uniform(0.006, 0.018))
    ex = np.minimum(half - ad, np.minimum(Yg - y0, y1 - Yg)); rel *= np.clip(ex / 0.9, 0, 1)
    rel += 0.075 * np.clip(ex / 0.9, 0, 1)   # r3c: lift the strip clear of the coarse main ground - the prints were sinking under it
    Z = np.vectorize(gz)(X, Yg) + rel + 0.004
    V = np.stack([X, Yg, Z], -1).reshape(-1, 3)
    ii, jj = np.meshgrid(np.arange(nx), np.arange(ny)); a = (jj * (nx + 1) + ii).ravel()
    F = np.stack([a, a + 1, a + nx + 2, a + nx + 1], -1)
    me = bpy.data.meshes.new("road_detail"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4))
    me.update(); me.shade_smooth()
    g1 = np.ones_like(ad).ravel(); g2 = np.maximum(np.clip(1 - np.abs(ad - 0.85) / 0.4, 0, 1), mk).ravel()
    for nm, arr in (("g1", g1), ("g2", g2)):
        at = me.attributes.new(nm, "FLOAT", "POINT"); at.data.foreach_set("value", arr.astype(np.float32))
    me.materials.append(gm); link(bpy.data.objects.new("road_detail", me))
    def gz2(x, y):
        if not (y0 < y < y1): return gz(x, y)
        u = x - 6.0 * math.sin(y / 140.0)
        if abs(u) >= half: return gz(x, y)
        return gz(x, y) + 0.004 + float(rel[min(ny, max(0, int(round((y - y0) / step)))), min(nx, max(0, int(round((u + half) / step))))])
    return gz2


def road_stones(gz, yr=(-12.0, 30.0), n=380, seed=43):
    """r3c: real stones in the road - half-buried rounded rocks, mostly small, a few fist-sized, kicked toward the edges"""
    rng = random.Random(seed); mb = P.MB()
    for i in range(n):
        y = rng.uniform(*yr); u = rng.gauss(0, 1.5)
        if abs(u) > 3.3: continue
        x = road_x(y) + u; rr = rng.uniform(0.02, 0.05) if rng.random() < 0.85 else rng.uniform(0.06, 0.12)
        P.box(mb, (0, 0, 0), (rr * rng.uniform(1.4, 2.2), rr * rng.uniform(1.2, 1.9), rr * rng.uniform(0.8, 1.3)),
              M=Matrix.Translation((x, y, gz(x, y) + rr * 0.25)) @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, "X"),
              bevel=rr * 0.45, bsegs=2, jitter=rr * 0.25, seed=i)
    o = mb.build("road_stones", [P.tex_mat("barn_stone", os.path.join(P.ASSETS, "stone_01", "textures", "stone_01_diff_1k.jpg"), "#8a8274", contrast=0.6, size=0.35, proj="BOX", rough=0.85, bump=0.35, mottle=0.4)], None, sharp=60)
    TC.add_ink(o, 0.006); return o


def tumbleweed(loc, r=0.45, seed=1, name="tumbleweed", tilt=0.4):
    """a dry tumbleweed: a loose ball of tangled, forking twigs"""
    rng = random.Random(seed); mb = P.MB(); c = Vector((0, 0, 0)); ctr = Vector(loc) + Vector((0, 0, r * 0.92))   # built round its own centre so it can spin in place
    for _ in range(320):   # many thin wiry stems, airy and see-through
        p = c + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() * r * rng.uniform(0.1, 0.95); pts = [p.copy()]
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        for i in range(9):
            d = (d + Vector((rng.gauss(0, 0.45), rng.gauss(0, 0.45), rng.gauss(0, 0.45)))).normalized(); p = p + d * r * 0.14
            if (p - c).length > r: p = c + (p - c).normalized() * r * rng.uniform(0.85, 1.0)
            pts.append(p.copy())
        P.sweep(mb, pts, rng.uniform(0.004, 0.0075), segs=4, caps=False)
    o = mb.build(name, [P.tex_mat("tumble_twig", "rough_wood", "#a8835a", size=0.2, contrast=0.7, rough=0.9)], None, sharp=0)
    o.location = ctr
    return o


def bird_mesh(mb, loc, yaw, flap, s=1.0, perched=False):
    """a small dark bird: body, head, tail; flying = wings out in a V (flap -1..1), perched = wings folded"""
    M = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s, 4)
    P.box(mb, (0, 0, 0), (0.26, 0.09, 0.09), M=M, bevel=0.03); P.box(mb, (0.15, 0, 0.04), (0.08, 0.07, 0.07), M=M, bevel=0.025)
    P.box(mb, (-0.17, 0, 0.0), (0.12, 0.08, 0.02), M=M @ Matrix.Rotation(0.2, 4, "Y"))
    if perched:
        for sy in (-1, 1): P.box(mb, (0.0, sy * 0.045, 0.01), (0.18, 0.02, 0.06), M=M)
        return
    for sy in (-1, 1):
        a = sy * (0.35 + 0.5 * flap); Mw = M @ Matrix.Rotation(a, 4, "X")
        P.box(mb, (0.0, sy * 0.2, 0), (0.14, 0.36, 0.012), M=Mw); P.box(mb, (-0.03, sy * 0.45, 0.06 * flap * sy * sy), (0.1, 0.2, 0.01), M=Mw @ Matrix.Rotation(-a * 0.5, 4, "X"))


def chicken(loc, yaw, seed=0, peck=False, name="chicken"):
    """a plump farmyard hen: round body, tail fan, head, red comb and wattle, yellow beak and legs; pecking = head down"""
    rng = random.Random(seed); col = rng.choice(["#f2ece0", "#b86a34", "#8a4a26", "#f2ece0", "#2a2622"]); root = P._root(name, loc, yaw)
    bd = P.MB(); P.lathe(bd, [(0, 0.12), (0.12, 0.14), (0.17, 0.24), (0.15, 0.34), (0.08, 0.4), (0, 0.41)], 16, M=Matrix.Rotation(-1.2, 4, "Y") @ Matrix.Scale(1.0, 4))
    for k in range(5): P.box(bd, (-0.2, (k - 2) * 0.03, 0.33 + 0.02 * abs(k - 2)), (0.05, 0.035, 0.16), M=Matrix.Rotation(-0.5, 4, "Y"), bevel=0.015)
    hx, hz = (0.2, 0.18) if peck else (0.16, 0.42)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.065, location=(0, 0, 0)); hd = bpy.context.active_object; hd.name = name + "_head"
    hd.parent = root; hd.location = (hx, 0, hz)
    bd.build(name + "_body", [flat_mat("hen_" + col, col, 0.8)], root, sharp=0)
    hd.data.materials.append(flat_mat("hen_" + col, col, 0.8))
    ac = P.MB(); P.box(ac, (hx - 0.01, 0, hz + 0.07), (0.07, 0.015, 0.05), bevel=0.012); P.box(ac, (hx + 0.05, 0, hz - 0.06), (0.025, 0.015, 0.05), bevel=0.01)
    ac.build(name + "_comb", [flat_mat("hen_comb", "#d42a2a", 0.5)], root)
    bk = P.MB(); P.tube(bk, (hx + 0.05, 0, hz - 0.005), (hx + 0.1, 0, hz - 0.02 - (0.04 if peck else 0)), 0.012, segs=6, rfn=lambda t: 1 - 0.8 * t)
    for sy in (-1, 1): P.tube(bk, (0.0, sy * 0.05, 0.14), (0.02, sy * 0.05, 0.0), 0.008, segs=5); P.box(bk, (0.04, sy * 0.05, 0.004), (0.07, 0.03, 0.008))
    bk.build(name + "_beak", [flat_mat("hen_beak", "#e8b030", 0.5)], root)
    for o in [o for o in bpy.data.objects if o.name.startswith(name) and o.type == "MESH"]:
        try: TC.add_ink(o, 0.006)
        except Exception: pass
    return root


def bunting(pts, gz=None, n_per_m=2.2, name="bunting", cols=("#c8302a", "#f2ece0", "#2a4a8a"), designs=(0, 1, 2, 3), seed=0):
    """a sagging string of sewn cotton pennants between points. r3b (user 2026-11-29: "I like the pennant string... add
    more detail onto those"): patterned cloth flags from tex/bunting_atlas.png (hems, stars, stripes, dots, sun-fading),
    each one rippling and twisting a little in the breeze, a thicker twisted cord, and a little slack drop at each flag"""
    rng = random.Random(seed + 77); ln = P.MB(); fl = P.MB(); k = 0; R = 5
    for a, b in zip(pts, pts[1:]):
        A, B = Vector(a), Vector(b); L_ = (B - A).length; n = max(2, int(L_ * n_per_m)); line = []
        for i in range(n + 1):
            t = i / n; p = A.lerp(B, t); p.z -= 0.18 * L_ * 0.12 * math.sin(math.pi * t); line.append(p)
        P.sweep(ln, line, 0.009, segs=6)
        d = (B - A).normalized(); sd = d.cross(Vector((0, 0, 1))).normalized()
        for p0, p1 in zip(line[:-1], line[1:]):
            ds = designs[k % len(designs)]; k += 1; u0, v0 = (ds % 3) / 3.0, 1.0 - (ds // 3 + 1) / 2.0
            ln_ = rng.uniform(0.3, 0.36); tw = rng.uniform(-0.25, 0.25); amp = rng.uniform(0.02, 0.05); ph = rng.uniform(0, 6.28)
            q0 = p0 + d * 0.025; q1 = p1 - d * 0.025; tip = (p0 + p1) / 2 + Vector((0, 0, -ln_)) + sd * (0.06 * tw) + d * (0.03 * tw)
            rows = []
            for r_ in range(R + 1):
                s_ = r_ / R; L0 = q0.lerp(tip, s_); L1 = q1.lerp(tip, s_)
                row = []
                for c_ in range(3):
                    w_ = c_ / 2.0; pt = L0.lerp(L1, w_)
                    pt = pt + sd * (amp * math.sin(math.pi * s_) * math.sin(ph + 2.2 * w_) + 0.05 * tw * s_ * s_)
                    uu = (w_ * (1 - s_) + 0.5 * s_); vv = 1 - s_
                    row.append((fl.vert(pt), (u0 + uu / 3.0, v0 + vv / 2.0)))
                rows.append(row)
            for r_ in range(R):
                for c_ in range(2):
                    a_, b_, c2, d2 = rows[r_][c_], rows[r_][c_ + 1], rows[r_ + 1][c_ + 1], rows[r_ + 1][c_]
                    if r_ == R - 1: fl.face([a_[0], b_[0], c2[0]], [a_[1], b_[1], c2[1]])
                    else: fl.face([a_[0], b_[0], c2[0], d2[0]], [a_[1], b_[1], c2[1], d2[1]])
    ln.build(name + "_line", [P.rope_mat("bunt_cord", "#5a4a38")], None)
    fm = image_mat("bunt_cloth", os.path.join(TEX, "bunting_atlas.png"), rough=0.85, bump=0.25)
    bb = fm.node_tree.nodes["Principled BSDF"]; bb.inputs["Sheen Weight"].default_value = 0.4; bb.inputs["Subsurface Weight"].default_value = 0.0
    bb.inputs["Transmission Weight"].default_value = 0.0
    if fl.f: fl.build(name + "_flags", [fm], None, solidify=0.004, sharp=0)


def laundry_line(a, b, gz, name="laundry"):
    """two poles, a sagging line, a few washed things pegged on it"""
    A = Vector((a[0], a[1], gz(*a))); B = Vector((b[0], b[1], gz(*b))); po = P.MB()
    for p in (A, B): P.box(po, (p.x, p.y, p.z + 1.1), (0.08, 0.08, 2.2), grain=2, mi=0, mi_end=1)
    po.build(name + "_poles", [M_plank("#6a5038", "laundry_pole"), P.endgrain_mat("laundry_end")], None, sharp=40)
    ln = P.MB(); line = [A.lerp(B, i / 20) + Vector((0, 0, 2.05 - 0.25 * math.sin(math.pi * i / 20))) for i in range(21)]; P.sweep(ln, line, 0.006, segs=4)
    ln.build(name + "_line", [flat_mat("bunt_line", "#3a3028", 0.6)], None)
    d = (B - A).normalized(); rng = random.Random(3)
    for k, (t, w, h, c) in enumerate(((0.2, 0.9, 1.0, "#e8e2d4"), (0.42, 0.55, 0.8, "#6a8ab8"), (0.62, 0.7, 0.95, "#c8504a"), (0.82, 0.5, 0.6, "#e8d8a8"))):
        p = A.lerp(B, t) + Vector((0, 0, 2.05 - 0.25 * math.sin(math.pi * t))); bm = bmesh.new(); rows = []
        for j in range(7):
            row = []
            for i in range(7):
                u = (i / 6 - 0.5) * w; v = -j / 6 * h; q = p + d * u + Vector((0, 0, v)) + d.cross(Vector((0, 0, 1))) * (0.05 * math.sin(i * 1.3 + k) * (j / 6))
                row.append(bm.verts.new(q))
            rows.append(row)
        for j in range(6):
            for i in range(6): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
        me = bpy.data.meshes.new(name + "_cloth"); bm.to_mesh(me); bm.free(); me.shade_smooth()
        me.materials.append(P.tex_mat("laundry_" + c[1:], "rough_linen", c, size=0.3, contrast=0.4, proj="BOX", rough=0.9)); link(bpy.data.objects.new(name + "_cloth", me))


def yard_life(gz, cam=None, seed=41):
    """things happening: a tumbleweed rolling across the yard, crows wheeling overhead and sat along the false fronts,
    hens pecking round the well, bunting over the street, washing on a line"""
    rng = random.Random(seed)
    def clear(x, y, r=2.0): return cam is None or (Vector((x, y)) - Vector(cam.location[:2])).length > r
    for (x, y, r_, sd) in ((3.0, -3.2, 0.45, 1), (-9.5, 2.5, 0.35, 2), (11.0, 11.5, 0.4, 3), (-3.1, -5.4, 0.42, 4), (2.2, 5.6, 0.38, 5), (-0.45, -4.7, 0.42, 6)):
        if clear(x, y): tw = tumbleweed((x, y, gz(x, y)), r_, seed=sd, name="tumbleweed%d" % sd); tw.rotation_euler = (0.3 * sd, 0.5, 0.2)
    fb = P.MB()
    for k in range(14):   # crows wheeling over the town
        a = rng.uniform(0, 6.28); x, y, z = rng.uniform(-30, 30), rng.uniform(25, 60), rng.uniform(10, 24)
        bird_mesh(fb, (x, y, z), a, rng.uniform(-1, 1), s=rng.uniform(1.6, 2.2))
    for (x0, w) in ((-21.0, 7.0), (-13.4, 6.0), (-6.8, 8.0), (1.8, 6.5)):   # sat along the false fronts' cornices
        for _ in range(rng.randint(1, 3)):
            bx = x0 + rng.uniform(0.3, w - 0.3); bird_mesh(fb, (bx, 15.05, 6.35 + rng.uniform(-0.6, 0.3)), rng.uniform(-0.6, 0.6) - math.pi / 2, 0, s=1.4, perched=True)
    fb.build("crows", [flat_mat("crow", "#24201e", 0.45, coat=0.2)], None)
    for k, (cx, cy) in enumerate(((-8.4, 4.2), (-7.6, 3.4), (-5.6, 4.9), (-9.2, 5.6), (-4.4, 7.6), (-2.6, 5.2), (6.6, 10.4))):
        if clear(cx, cy, 1.5): chicken((cx, cy, gz(cx, cy)), rng.uniform(0, 6.28), seed=k, peck=(k % 2 == 0), name="hen%d" % k)
    bunting([(-21.0, 12.4, 3.7), (-6.0, 12.6, 4.1), (8.0, 12.4, 3.8), (22.0, 12.6, 3.9)], name="bunting_front")
    bunting([(-10.0, 12.4, 4.2), (-14.0, 4.0, 3.6)], name="bunting_cross", designs=(4, 0, 5, 1), seed=2)
    laundry_line((-15.5, 10.4), (-11.0, 11.8), gz)


def road_gz(x, y):
    rd = abs(x - road_x(y))
    berm = 0.0 if rd < 3.2 else min(0.35, (rd - 3.2) * 0.12)
    rut = -0.05 * (math.exp(-((rd - 0.85) / 0.25) ** 2))
    return berm + rut + 0.12 * fbm(x, y, 0.05, 3, 6.0) * min(1.0, rd / 4)


def road_x(y): return 6.0 * math.sin(y / 140.0)


def signpost(loc, gz, txt="CITY  3 MI", rot_z=0.0):
    """a leaning roadside signpost with one pointing board"""
    x, y = loc; root = P._root("signpost", (x, y, gz(x, y)), rot_z); mb = P.MB()
    P.box(mb, (0, 0, 1.2), (0.12, 0.12, 2.4), bevel=0.01, grain=2, mi=0, mi_end=1)
    P.box(mb, (0.55, -0.08, 2.05), (1.5, 0.05, 0.34), bevel=0.01, grain=0, mi=0, mi_end=1)
    mb.build("signpost_wood", [M_plank("#8a6a4a", "sign_wood"), P.endgrain_mat("sign_end")], root, sharp=40)
    root.rotation_euler.y = 0.06
    t = text_mesh(txt, 0.2, (0.5, -0.112, 2.05), (math.pi / 2, 0, 0), col="#2a1c14"); t.parent = root
    return root


def torrent(gz, y0=-30, y1=170, w=3.5, depth=0.22):
    """the pee flood: a fast brown-gold torrent filling the road, with a standing wave crest, foam streaks and churning bumps"""
    bm = bmesh.new(); rows = []
    for j in range(int(y1 - y0) * 2 + 1):
        y = y0 + j * 0.5; row = []
        for i in range(33):
            u = -1 + 2 * i / 32; x = road_x(y) + u * w
            edge = max(0.0, 1 - abs(u) ** 6)
            z = gz(x, y) + depth * edge + 0.06 * noise.noise(Vector((x * 1.1, y * 0.45, 0))) * edge + 0.04 * noise.noise(Vector((x * 3.0, y * 1.6, 2))) * edge
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for j in range(len(rows) - 1):
        for i in range(32): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    me = bpy.data.meshes.new("flood"); bm.to_mesh(me); bm.free(); me.shade_smooth()
    m = bpy.data.materials.new("flood"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.05; b.inputs["Transmission Weight"].default_value = 0.35; b.inputs["IOR"].default_value = 1.33
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.5, 0.45, 1); Lk(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 10; Lk(mp.outputs[0], nz.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; Lk(nz.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs[0], b.inputs["Normal"])
    fo = N.new("ShaderNodeMapRange"); fo.inputs["From Min"].default_value = 0.58; fo.inputs["From Max"].default_value = 0.68; Lk(nz.outputs["Fac"], fo.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    [x for x in mx.inputs if x.identifier == "A_Color"][0].default_value = lin("#c8a040"); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = lin("#fbf4e0")
    Lk(fo.outputs["Result"], mx.inputs["Factor"]); Lk(mx.outputs[2], b.inputs["Base Color"])
    me.materials.append(m); o = link(bpy.data.objects.new("flood", me)); return o


def build_road(time="noon", herd_n=60, herd_mode="walk", seed=4, cam=None, flood=False, tails=0.0, herd_y0=4, skinny=0.0, herd_y1=120):
    """S7 r2: cloud sky, a busier roadside (farmhouse, barn + silo, windmill, hay, a parked wagon, a signpost), fewer cows;
    herd_mode 'gallop' = the herd running off; flood = the pee torrent and skinny cows"""
    gz = road_gz
    sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 1.0, sky_only=(1.05, 0.85), sun_az=-50, sat=1.35)
    s = sun(sky_sun_az(-50), 40, 8.0, "#fff2dc", angle=KEY_ANGLE); key = key_from_sun(s); bounce_fill(s, 0.4, "#fff4e4")   # r3d: the lamp sits where the sky's sun glows
    haze((0, 400, 20), (900, 1300, 40), 0.0009, "#fff2e0", 0.5)
    hc = "#d4d8dc"
    gm = ground_mat("road", [("leafy_grass", "#8a9048", 3.0, 0.5), ("gravel_road", "#b09a7a", 3.0, 0.6), ("rocky_trail", "#86704f", 2.5, 0.7)], haze_col=hc, haze_d=(150, 1100, 0.85))   # r3c: darker packed dirt in the ruts + prints so they read
    ground("ground", (240, 1400), (160, 700), gz, gm, {"g1": lambda x, y: 1.0 if abs(x - road_x(y)) < 3.6 else 0.0, "g2": lambda x, y: max(0, 1 - abs(abs(x - road_x(y)) - 0.85) / 0.4)}, center=(0, 640))
    hm = ground_mat("hills", [("forest_ground_04", "#8a9a5a", 8, 0.4)], haze_col=hc, haze_d=(150, 1500, 0.95))
    hill_ring("hills", 0, 0, 260, 1700, 110, hm, seed=7.0, gaps=lambda a: 0.12 if abs(a - math.pi / 2) < 0.3 else 1.0)
    skyline(0, 1250, 520, seed=9, haze_col=hc)
    for sd in (-1, 1):
        fence([(road_x(y) + sd * 4.6, y) for y in range(-30, 400, 4)], gz, seed=seed + (sd > 0))
    telegraph_line(-30, 900, 9.0, gz, 45)
    # the roadside farms
    def at(dx, y): x = road_x(y) + dx; return (x, y, gz(x, y) - 0.05)
    F.farmhouse(at(17.0, 26.0), math.radians(95)); F.barn(at(-24.0, 48.0), math.radians(-80), name="road_barn")
    F.silo(at(-31.0, 60.0), 0.0, name="road_silo"); F.windmill(at(26.0, 44.0), math.radians(-90), spin=0.4)
    F.hay(at(-12.0, 22.0), 0.4); F.hay(at(12.0, 60.0), 1.3, layers=(2, 1)); F.water_tower(at(30.0, 90.0), 0.0, name="road_wtower")
    F.barn(at(22.0, 120.0), math.radians(100), color="#8a5a3a", name="road_barn2")
    wagon(at(-6.4, 14.0), rot_z=math.radians(84), load=0.0, name="road_wagon")
    signpost((road_x(9.0) + 5.3, 9.0), gz, rot_z=math.radians(-8))
    gt = ("#2a3818", "#7a8a40", "#d8d090")
    def fields(r):
        y = r.uniform(-30, 160); x = road_x(y) + r.choice((-1, 1)) * r.uniform(4.9, 60)
        if cam is not None and (Vector((x, y)) - Vector(cam.location[:2])).length < 2.5: return None
        return (x, y)
    grass_scatter(2600, fields, gz, gt, (0.3, 0.8), seed=11)
    gz = road_detail_ground(gm, gz)   # r3c: ruts, hoof + boot prints with real depth
    road_dressing(gz, cam)   # r3: replaces the old rock_07 road scatter
    trees(24, lambda r: (r.choice((-1, 1)) * r.uniform(20, 120), r.uniform(-20, 600)), gz, (7, 12), seed=12, leaf="#8aa060")
    motes((0, 15, 2.5), (20, 40, 5), 900, "#fff4dc", seed=6, emit=0.35)
    if herd_mode == "gallop":   # the dust the running herd kicks up
        mist((road_x(30), 30, 0.8), (9, 50, 3.0), 0.5, 2.0, color="#e8d8bc", scale=0.25, aniso=0.4, name="road_dust")
    if flood: torrent(gz)
    rng = random.Random(seed); cows = []
    if herd_n:
        reg = Region(lambda x, y: abs(x - road_x(y)) < 3.0, (-12, 12, herd_y0, herd_y1))
        pts = pack(reg, herd_n, gz, lambda x, y: math.pi / 2 + rng.uniform(-0.15, 0.15), rng, spacing=1.6 if herd_mode == "gallop" else 1.3)
        if herd_mode == "gallop": acts = [("Gallop", 2), ("Gallop", 6), ("Gallop", 10), ("Gallop", 14), ("Gallop", 4), ("Gallop", 12)]
        else: acts = [("Walk", 4), ("Walk", 10), ("Walk", 16), ("Walk", 22), ("Idle", 10), ("Walk", 28)]
        bl = 0.0 if skinny else 1.0
        V = [cow_variant(k, a, f, bloat=bl, skinny=skinny, tail_up=tails) for k, (a, f) in zip(range(6), acts)]
        cows = herd(pts, V, rng)
    return dict(key=key, gz=gz, sun=s, cows=cows, a={})


def facade_mat(name, png, u_m=16.0, v_m=24.0, tint=None):
    """an image tiled over axis-aligned building faces: u along x+y, v up z (metres per tile)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); Lk(tc.outputs["Object"], sx.inputs[0])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; Lk(sx.outputs["X"], ad.inputs[0]); Lk(sx.outputs["Y"], ad.inputs[1])
    mu = N.new("ShaderNodeMath"); mu.operation = "DIVIDE"; Lk(ad.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = u_m
    mv = N.new("ShaderNodeMath"); mv.operation = "DIVIDE"; Lk(sx.outputs["Z"], mv.inputs[0]); mv.inputs[1].default_value = v_m
    cb = N.new("ShaderNodeCombineXYZ"); Lk(mu.outputs[0], cb.inputs["X"]); Lk(mv.outputs[0], cb.inputs["Y"])
    t = N.new("ShaderNodeTexImage"); t.image = _img(png); t.extension = "REPEAT"; Lk(cb.outputs[0], t.inputs["Vector"])
    col = t.outputs["Color"]
    if tint:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        Lk(col, [x for x in mx.inputs if x.identifier == "A_Color"][0]); [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = lin(tint); col = mx.outputs[2]
    Lk(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.12; b.inputs["Metallic"].default_value = 0.3; b.inputs["Coat Weight"].default_value = 0.6
    return m


def screen_mat(k, strength=3.0):
    nm = "screen_%d" % k; m = bpy.data.materials.get(nm)
    if m: return m
    return image_mat(nm, os.path.join(TEX, "screen_%d.png" % k), 0.15, emit=strength, coat=1.0)


def monitor(mb_bezel, loc, yaw, w=0.62, h=0.38, k=0, tilt=0.08):
    """a flat monitor on a little stand: bezel box (into mb_bezel) + an emissive screen plane"""
    x, y, z = loc; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z")
    P.box(mb_bezel, (0, 0, h / 2 + 0.16), (w + 0.03, 0.035, h + 0.03), M=M @ Matrix.Rotation(-tilt, 4, "X"))
    P.box(mb_bezel, (0, 0.03, 0.08), (0.05, 0.03, 0.16), M=M); P.box(mb_bezel, (0, 0.03, 0.005), (0.24, 0.16, 0.01), M=M)
    sp = plane("screen", w, h, screen_mat(k), (0, 0, 0), (0, 0, 0))
    sp.matrix_world = M @ Matrix.Rotation(-tilt, 4, "X") @ Matrix.Translation((0, -0.019, h / 2 + 0.16))
    sp.visible_shadow = False
    return sp


def build_exchange_modern(seed=8, cam=None, stack_swell=0.0, burst=False, burst_clear=None):
    """S8 r2 (user: "modern day Wall Street... actual buildings and graphs and an actual trading floor"): a glass-walled
    trading floor high in a tower - polished floor, rows of trading desks with 3-screen stations and office chairs, a giant
    LED chart wall, a running stock ticker band, a round trading post with a ring of screens, skyscrapers through the glass,
    ceiling light strips. The share stack + watering can stay on their own table for the gag."""
    gz = lambda x, y: 0.0; rng = random.Random(seed)
    sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 1.0, sky_only=(1.0, 0.5), sun_az=180, sat=1.2)
    s = sun(180, 28, 6.0, "#fff0dc", angle=0.6); key = key_from_sun(s, 30, (0, 0, 2))
    W_, D_, H_ = 34.0, 22.0, 8.0
    # floor: polished dark stone with a faint tile grid
    fm = bpy.data.materials.new("trade_floor"); fm.use_nodes = True; nt = fm.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); br = N.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 0.5; br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = lin("#3c4048"); br.inputs["Color2"].default_value = lin("#34383f"); br.inputs["Mortar"].default_value = lin("#202228")
    br.offset = 0.0; Lk(tc.outputs["Object"], br.inputs["Vector"]); Lk(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.3; b.inputs["Coat Weight"].default_value = 0.35
    plane("floor", W_, D_, fm, (0, 0, 0), (-math.pi / 2, 0, 0))
    wall = flat_mat("trade_wall", "#22304a", 0.5); ceil = flat_mat("trade_ceiling", "#2a2e36", 0.7)
    mb = P.MB()
    P.box(mb, (0, D_ / 2 + 0.3, H_ / 2), (W_, 0.6, H_)); P.box(mb, (W_ / 2 + 0.3, 0, H_ / 2), (0.6, D_, H_)); P.box(mb, (0, -D_ / 2 - 0.3, H_ / 2), (W_, 0.6, H_))
    mb.build("trade_walls", [wall], None, sharp=30)
    cb_ = P.MB(); P.box(cb_, (0, 0, H_ + 0.3), (W_ + 1.2, D_ + 1.2, 0.6)); cb_.build("trade_ceiling", [ceil], None)
    # ceiling light strips (they light the floor) + coffer beams
    lm = flat_mat("strip_light", "#f4f6ff", emit=4.0); lb = P.MB(); bb = P.MB()
    for y in range(-9, 11, 3):
        P.box(lb, (0, y, H_ - 0.06), (W_ - 3, 0.18, 0.04)); P.box(bb, (0, y + 1.5, H_ - 0.2), (W_, 0.3, 0.4))
    lb.build("strips", [lm], None); bb.build("coffers", [flat_mat("coffer", "#30343e", 0.6)], None)
    for y in (-6, 0, 6):
        ld = bpy.data.lights.new("strip_area", "AREA"); ld.shape = "RECTANGLE"; ld.size = W_ - 4; ld.size_y = 2.5; ld.energy = 2000; ld.color = lin("#f2f4ff")[:3]
        o = link(bpy.data.objects.new("strip_area", ld)); o.location = (0, y, H_ - 0.3)
    # the glass wall on -x: floor-to-ceiling panes with mullions, the towers outside
    gl = bpy.data.materials.new("curtain_glass"); gl.use_nodes = True; gb = gl.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = lin("#c8d8e4"); gb.inputs["Roughness"].default_value = 0.02; gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["IOR"].default_value = 1.1
    pg = plane("glasswall", D_, H_, gl, (-W_ / 2, 0, H_ / 2), (0, 0, math.pi / 2)); pg.visible_shadow = False
    mm = P.MB()
    for y in [-D_ / 2 + k * 2.2 for k in range(11)]: P.box(mm, (-W_ / 2, y, H_ / 2), (0.12, 0.1, H_))
    for z in (0.1, 2.8, H_ - 0.1): P.box(mm, (-W_ / 2, 0, z), (0.14, D_, 0.12))
    mm.build("mullions", [flat_mat("mullion", "#2a2e36", 0.3, metal=1.0)], None)
    tw = [facade_mat("tower_a", os.path.join(TEX, "tower_windows.png")), facade_mat("tower_b", os.path.join(TEX, "tower_windows_b.png"), 12, 18, tint="#d8e0f0"),
          facade_mat("tower_c", os.path.join(TEX, "tower_windows.png"), 10, 30, tint="#f0d8c0")]
    for k in range(26):   # the skyline outside, near ones big, far ones hazed; the floor sits ~40 m up
        x = -W_ / 2 - rng.uniform(25, 220); y = rng.uniform(-160, 160); w = rng.uniform(14, 30); d = rng.uniform(14, 30); h = rng.uniform(30, 150)
        tb = P.MB(); P.box(tb, (0, 0, h / 2), (w, d, h)); P.box(tb, (0, 0, h + 3), (w * 0.6, d * 0.6, 6))
        o = tb.build("tower", [rng.choice(tw)], None); o.location = (x, y, -45)
    haze((-120, 0, 30), (200, 400, 160), 0.0012, "#dce6f2", 0.4, name="city_haze")
    # the back wall: the giant LED chart + the ticker band + two side screens
    plane("chart_wall", 12.8, 6.4, image_mat("wall_chart", os.path.join(TEX, "wall_chart.png"), 0.2, emit=2.2), (2.0, D_ / 2 - 0.05, 4.1), (0, 0, 0)).visible_shadow = False
    tk = image_mat("ticker", os.path.join(TEX, "ticker.png"), 0.2, emit=3.0)
    for k, x in enumerate((-W_ / 2 + 11.5, W_ / 2 - 11.5)):
        plane("ticker%d" % k, 23.0, 0.9, tk, (x, D_ / 2 - 0.06, 7.55), (0, 0, 0)).visible_shadow = False
    for k, x in enumerate((-9.5, 13.0)):
        plane("side_screen%d" % k, 5.0, 3.1, screen_mat(2 + k * 5, 2.4), (x, D_ / 2 - 0.05, 4.4), (0, 0, 0)).visible_shadow = False
    tk2 = plane("ticker_r", 21.0, 0.9, tk, (W_ / 2 - 0.06, 0, 7.55), (0, 0, -math.pi / 2)); tk2.visible_shadow = False
    # trading desks: long rows of stations, 3 screens each, office chairs
    desk_m = flat_mat("desk_top", "#e8e6e2", 0.35, coat=0.3); desk_b = flat_mat("desk_body", "#3a3e48", 0.5)
    bez = P.MB(); dt = P.MB(); db = P.MB(); ch = P.MB()
    rows = [(0.8, (-15.5, 15.5)), (4.0, (-15.5, 15.5)), (7.2, (-15.5, 15.5)), (-3.6, (-15.5, -3.0)), (-3.6, (8.5, 15.5))]
    kk = 0
    for (ry, (xa, xb)) in rows:
        L_ = xb - xa; P.box(dt, ((xa + xb) / 2, ry, 0.74), (L_, 1.5, 0.04)); P.box(db, ((xa + xb) / 2, ry, 0.36), (L_ - 0.2, 0.25, 0.72))
        P.box(db, ((xa + xb) / 2, ry, 0.95), (L_, 0.06, 0.36))   # the privacy rail down the middle
        for side in (-1, 1):
            x = xa + 0.9
            while x < xb - 0.8:
                for j, dx in enumerate((-0.62, 0.0, 0.62)):
                    monitor(bez, (x + dx, ry + side * 0.28, 0.76), 0.0 if side < 0 else math.pi, k=(kk + j) % 8)
                cx_, cy_ = x + rng.uniform(-0.1, 0.1), ry + side * 1.25
                P.box(ch, (cx_, cy_, 0.48), (0.5, 0.5, 0.08)); P.box(ch, (cx_, cy_ + side * 0.24, 0.85), (0.48, 0.06, 0.7)); P.box(ch, (cx_, cy_, 0.24), (0.06, 0.06, 0.48))
                P.box(ch, (cx_, cy_, 0.03), (0.55, 0.08, 0.04)); P.box(ch, (cx_, cy_, 0.03), (0.08, 0.55, 0.04))
                x += 1.95; kk += 1
    dt.build("desk_tops", [desk_m], None); db.build("desk_bodies", [desk_b], None)
    bez.build("bezels", [flat_mat("bezel", "#111318", 0.3)], None); ch.build("chairs", [flat_mat("chair", "#16181e", 0.45, coat=0.2)], None)
    # a round trading post: a counter ring with screens all round above it on a column
    px, py = -9.0, -7.2; tp = P.MB()
    P.lathe(tp, [(0, 0), (1.9, 0), (1.9, 1.1), (1.7, 1.15), (1.7, 0.1), (0, 0.1)], 48, M=Matrix.Translation((px, py, 0)))
    P.lathe(tp, [(0.0, 1.1), (0.35, 1.1), (0.35, H_), (0.0, H_)], 24, M=Matrix.Translation((px, py, 0)))
    P.lathe(tp, [(0.0, 3.0), (1.7, 3.0), (1.75, 3.9), (0.0, 3.9)], 12, M=Matrix.Translation((px, py, 0)))
    tp.build("post", [flat_mat("post_body", "#2a3040", 0.35, coat=0.4)], None)
    for k in range(12):
        a = k * math.pi / 6; sp = plane("post_screen", 0.86, 0.72, screen_mat(k % 8, 2.6), (px + 1.78 * math.cos(a), py + 1.78 * math.sin(a), 3.45), (0, 0, a + math.pi / 2))
        sp.visible_shadow = False
    # square columns clad with screens
    cm_ = P.MB()
    for (x, y) in ((-6.0, 2.4), (6.0, 2.4), (-6.0, -6.0), (12.0, -6.0)):
        P.box(cm_, (x, y, H_ / 2), (0.9, 0.9, H_))
        for k in range(4):
            a = k * math.pi / 2; plane("col_screen", 0.8, 1.2, screen_mat((k + int(x)) % 8, 2.2), (x + 0.46 * math.sin(a), y - 0.46 * math.cos(a), 3.0), (0, 0, a)).visible_shadow = False
    cm_.build("columns", [flat_mat("col_clad", "#262a34", 0.3, coat=0.5)], None)
    # floor tickets
    pm = image_mat("paper", os.path.join(TEX, "cert_1.png"), 0.7)
    for k in range(50):
        x = rng.uniform(-14, 14); y = rng.uniform(-9, 9)
        plane("floorpaper", 0.28, 0.2, pm, (x, y, 0.004 + k * 0.0002), (math.pi / 2, 0, rng.uniform(0, 6.28)))
    # the share stack on its own high table (the watering-can gag)
    stx, sty = 1.5, -4.5; tt = P.MB()
    P.lathe(tt, [(0, 0), (0.35, 0), (0.35, 0.03), (0.05, 0.05), (0.05, 0.76), (0.48, 0.76), (0.48, 0.79), (0, 0.79)], 32, M=Matrix.Translation((stx, sty, 0)))
    tt.build("stack_table", [flat_mat("table_steel", "#c8ccd4", 0.25, metal=1.0)], None)
    stack = share_stack((stx, sty, 0.79), swell=stack_swell)
    asset("dl_ph_models/watering_can_metal_01", (stx + 0.65, sty - 0.25, 0.79), 2.6, 0.32)
    haze((0, 0, H_ / 2), (W_ - 0.2, D_ - 0.2, H_ - 0.2), 0.0012, "#e8f0ff", 0.6, name="hall_dust")
    motes((-2, -3, 3), (20, 12, 5), 220, "#f0f4ff", r=(0.002, 0.005), seed=8, emit=0.15)
    if burst:
        cm2 = [image_mat("cert%d" % k, os.path.join(TEX, "cert_%d.png" % k), 0.7) for k in range(4)]
        for k in range(160):
            x = stx + rng.gauss(0, 2.0); y = sty + rng.gauss(0, 1.6); z = 0.8 + abs(rng.gauss(0, 2.8))
            if burst_clear:
                c0 = Vector(burst_clear[:3]); c1 = Vector(burst_clear[3:6]); dv = c1 - c0; t = max(0.0, min(1.0, (Vector((x, y, z)) - c0).dot(dv) / dv.length_squared))
                if (Vector((x, y, z)) - (c0 + dv * t)).length < burst_clear[6]: continue
            plane("flyer", 0.3, 0.21, rng.choice(cm2), (x, y, z), (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)))
    return dict(key=key, gz=gz, sun=s, stack=stack, a=dict(stack=Vector((stx, sty, 0.79))))


# ============================================================== r3: the 1980s trading floor
def crt_mat(k, strength=2.4):
    nm = "crt_%d" % k; m = bpy.data.materials.get(nm)
    return m or image_mat(nm, os.path.join(TEX, "crt_%d.png" % k), 0.15, emit=strength, coat=0.8)


def crt_terminal(mb_case, mb_key, loc, yaw, k=0, s=1.0, keyboard=True, scr=None):
    """a beige 1980s terminal: deep boxy case with a tapered back, a bulging dark-rimmed screen (emissive), a keyboard"""
    x, y, z = loc; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s, 4)
    P.box(mb_case, (0, 0.04, 0.2), (0.44, 0.36, 0.36), M=M, bevel=0.02)
    P.box(mb_case, (0, 0.3, 0.19), (0.32, 0.2, 0.28), M=M, bevel=0.03)
    P.box(mb_case, (0, 0.04, 0.012), (0.36, 0.3, 0.024), M=M, bevel=0.006)
    if keyboard:
        P.box(mb_key, (0, -0.3, 0.018), (0.44, 0.17, 0.034), M=M @ Matrix.Rotation(0.08, 4, "X"), bevel=0.006)
    sp = plane("crt", 0.33, 0.25, scr or crt_mat(k), (0, 0, 0), (0, 0, 0)); sp.matrix_world = M @ Matrix.Translation((0, -0.142, 0.21)); sp.visible_shadow = False
    return sp


def desk_phone(mb_body, mb_cord, loc, yaw, seed=0):
    """a corded desk phone: body, handset on the cradle (or off it, dangling on its coiled cord)"""
    r = random.Random(seed); x, y, z = loc; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z")
    P.box(mb_body, (0, 0, 0.04), (0.2, 0.22, 0.08), M=M, bevel=0.02)
    off = r.random() < 0.45
    if off:   # handset knocked off, lying on the desk, coiled cord snaking back
        hx, hy = r.uniform(0.18, 0.3) * r.choice((-1, 1)), r.uniform(-0.25, -0.1)
        P.box(mb_body, (hx, hy, 0.025), (0.06, 0.24, 0.05), M=M @ Matrix.Rotation(r.uniform(-1, 1), 4, "Z"), bevel=0.018)
        a, b = Vector((0.08, 0.05, 0.06)), Vector((hx, hy, 0.03))
    else:
        P.box(mb_body, (0, 0, 0.11), (0.24, 0.06, 0.05), M=M, bevel=0.02); a, b = Vector((0.1, 0.0, 0.1)), Vector((0.1, -0.05, 0.02))
    pts = []
    for i in range(60):   # coiled cord: a helix along a sagging path
        t = i / 59; c = a.lerp(b, t); c.z = c.z - 0.06 * math.sin(math.pi * t); ang = i * 1.3
        pts.append(M @ (c + Vector((0.012 * math.cos(ang), 0, 0.012 * math.sin(ang)))))
    P.sweep(mb_cord, pts, 0.004, segs=4)


def paper_kit():
    """flat curled trading slips (5 colours) + crumpled balls -> collections for instancing"""
    cols = []
    for k in range(5):
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=4, y_segments=3, size=0.5); r = random.Random(k)
        for v in bm.verts: v.co = Vector((v.co.x * 0.21, v.co.y * 0.15, 0.004 + 0.012 * (v.co.x * 2) ** 2 * r.uniform(0.3, 1.0)))
        me = bpy.data.meshes.new("slip%d" % k); bm.to_mesh(me); bm.free()
        uv = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co.x / 0.21 + 0.5, co.y / 0.15 + 0.5)
        me.materials.append(bpy.data.materials.get("slip_%d" % k) or image_mat("slip_%d" % k, os.path.join(TEX, "slip_%d.png" % k), 0.8))
        col = bpy.data.collections.new("slipc%d" % k); col.objects.link(bpy.data.objects.new("slip%d" % k, me)); cols.append(col)
    for k in range(3):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.05)
        for v in bm.verts: v.co *= 1 + 0.35 * noise.noise(v.co * 40 + Vector((k * 3, 0, 0)))
        me = bpy.data.meshes.new("ball%d" % k); bm.to_mesh(me); bm.free(); me.materials.append(flat_mat("paper_ball", "#f0ece0", 0.8))
        col = bpy.data.collections.new("ballc%d" % k); col.objects.link(bpy.data.objects.new("ball%d" % k, me)); cols.append(col)
    return cols


def scatter_papers(cols, n, region, rng, air=False):
    k = 0; tries = 0
    while k < n and tries < n * 10:
        tries += 1; p = region(rng)
        if p is None: continue
        e = bpy.data.objects.new("paper", None); e.instance_type = "COLLECTION"
        e.instance_collection = cols[rng.randrange(5)] if rng.random() < 0.88 else cols[5 + rng.randrange(3)]
        x, y = p
        if air:
            e.location = (x, y, rng.uniform(1.0, 5.5)); e.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        else:
            e.location = (x, y, 0.001 + rng.uniform(0, 0.01)); e.rotation_euler = (rng.gauss(0, 0.06), rng.gauss(0, 0.06), rng.uniform(0, 6.28))
        s_ = rng.uniform(0.85, 1.2); e.scale = (s_, s_, s_); link(e); k += 1


def ticker_tape(pts, w=0.025, name="tape"):
    """a long curling paper ribbon along pts"""
    bm = bmesh.new(); prev = None
    P_ = [Vector(p) for p in pts]
    for i, c in enumerate(P_):
        d = (P_[min(i + 1, len(P_) - 1)] - P_[max(i - 1, 0)]).normalized(); side = d.cross(Vector((0, 0, 1)))
        if side.length < 1e-3: side = Vector((1, 0, 0))
        side.normalize(); tw = math.sin(i * 0.4) * 0.6; side = (side * math.cos(tw) + Vector((0, 0, 1)) * math.sin(tw)).normalized()
        row = (bm.verts.new(c - side * w), bm.verts.new(c + side * w))
        if prev: bm.faces.new((prev[0], prev[1], row[1], row[0]))
        prev = row
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(flat_mat("tape_paper", "#f2ecd8", 0.7))
    return link(bpy.data.objects.new(name, me))


def trading_pit(c, mb_step, mb_rail, tiers=((3.5, 0.6), (2.85, 0.3)), floor_r=2.2):
    """an octagonal stepped pit: tiers stepping DOWN toward the middle, a brass rail round the top"""
    x, y = c
    for (ro, h) in tiers:
        P.lathe(mb_step, [(floor_r if h <= 0.3 else tiers[1][0], 0.0), (ro, 0.0), (ro, h), (floor_r if h <= 0.3 else tiers[1][0], h)], 8, M=Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi / 8, 4, "Z"))
    ro = tiers[0][0]
    for k in range(8):
        a0 = math.pi / 8 + k * math.pi / 4; a1 = a0 + math.pi / 4
        if 4.3 < (a0 + a1) / 2 < 5.2: continue   # the gap you walk in through (toward the cameras)
        p0 = Vector((x + ro * 0.98 * math.cos(a0), y + ro * 0.98 * math.sin(a0), 1.55)); p1 = Vector((x + ro * 0.98 * math.cos(a1), y + ro * 0.98 * math.sin(a1), 1.55))
        P.tube(mb_rail, p0, p1, 0.03, segs=8)
        P.tube(mb_rail, p0, Vector((p0.x, p0.y, 0.6)), 0.025, segs=8)


def build_exchange_80a(seed=8, cam=None, stack_swell=0.0, burst=False, burst_clear=None):
    """S8 r3 (user: "way too futuristic... a normal 1980s trading floor, people screaming, papers everywhere, stocks
    plummeting, people getting angry... communicate what watered stock is"): a big old exchange hall - linoleum floor
    buried in trading slips and ticker tape, wood-panelled walls, an LED quote board with everything in red, the
    WATERED STOCK explainer board, two stepped trading pits with hanging CRT clusters, wood desks with beige terminals
    and corded phones, fluorescent drop ceiling, cigarette haze. The share stack + watering can keep their gag table."""
    gz = lambda x, y: 0.0; rng = random.Random(seed)
    sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 0.6, sky_only=(0.6, 0.3), sun_az=180, sat=1.0)
    s = sun(180, 28, 1.0, "#fff0dc", angle=0.6); key = key_from_sun(s, 30, (0, 0, 2))
    W_, D_, H_ = 34.0, 22.0, 8.5
    # floor: worn linoleum tiles
    fm = bpy.data.materials.new("lino_floor"); fm.use_nodes = True; nt = fm.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord"); br = N.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.6; br.inputs["Mortar Size"].default_value = 0.006
    br.inputs["Color1"].default_value = lin("#9a8e78"); br.inputs["Color2"].default_value = lin("#7e7466"); br.inputs["Mortar"].default_value = lin("#4a443a"); br.inputs["Bias"].default_value = 0.0
    br.offset = 0.0; br.squash = 1.0; Lk(tc.outputs["Object"], br.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; Lk(tc.outputs["Object"], nz.inputs["Vector"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
    Lk(br.outputs["Color"], [x for x in mx.inputs if x.identifier == "A_Color"][0]); Lk(nz.outputs["Color"], [x for x in mx.inputs if x.identifier == "B_Color"][0])
    Lk(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.45; b.inputs["Coat Weight"].default_value = 0.15
    plane("floor", W_, D_, fm, (0, 0, 0), (-math.pi / 2, 0, 0))
    # walls: walnut wainscot to 2.6 m, cream plaster above, a crown moulding
    wood = P.M_wood("wainscot", "#6a4228", tex="rough_wood", size=1.2, contrast=0.7, mottle=0.3)
    plaster = P.tex_mat("hall_plaster", "white_plaster_rough_01", "#d8ccb0", size=3.0, contrast=0.35, proj="BOX", rough=0.9)
    wl = P.MB(); pl = P.MB()
    for (c_, sz) in (((0, D_ / 2 + 0.3), (W_, 0.6)), ((W_ / 2 + 0.3, 0), (0.6, D_)), ((-W_ / 2 - 0.3, 0), (0.6, D_)), ((0, -D_ / 2 - 0.3), (W_, 0.6))):
        P.box(wl, (c_[0], c_[1], 1.3), (sz[0] + 0.12, sz[1] + 0.12, 2.6), grain=0)
        P.box(pl, (c_[0], c_[1], 2.6 + (H_ - 2.6) / 2), (sz[0], sz[1], H_ - 2.6))
    wl.build("wainscot", [wood], None, sharp=30); pl.build("upper_walls", [plaster], None, sharp=30)
    # drop ceiling + fluorescent troffers in a grid (they light the floor, slightly green-white)
    ct = P.MB(); P.box(ct, (0, 0, H_ + 0.05), (W_ + 1, D_ + 1, 0.1)); ct.build("drop_ceiling", [P.tex_mat("ceiling_tile", "white_plaster_rough_01", "#e8e4d8", size=0.6, contrast=0.4, proj="BOX")], None)
    tr = P.MB(); gr = P.MB()
    for x in range(-15, 16, 3):
        for y in range(-9, 11, 3): P.box(tr, (x, y, H_ - 0.02), (1.2, 0.6, 0.03))
    for x in [-W_ / 2 + 1.5 * k for k in range(23)]: P.box(gr, (x, 0, H_ - 0.01), (0.03, D_, 0.02))
    tr.build("troffers", [flat_mat("fluoro", "#f2f6ea", emit=3.2)], None); gr.build("tgrid", [flat_mat("tgrid", "#b8b4a8", 0.5)], None)
    for y in (-6, 0, 6):
        ld = bpy.data.lights.new("fluoro_area", "AREA"); ld.shape = "RECTANGLE"; ld.size = W_ - 4; ld.size_y = 3.0; ld.energy = 2600; ld.color = lin("#f4f2e4")[:3]
        o = link(bpy.data.objects.new("fluoro_area", ld)); o.location = (0, y, H_ - 0.3)
    # the back wall: LED quote board up top, the WATERED STOCK explainer under it, a big clock, more boards on the side walls
    qb = image_mat("quote_board", os.path.join(TEX, "quote_board.png"), 0.3, emit=2.6)
    plane("quote_board", 22.0, 5.2, qb, (0.0, D_ / 2 - 0.06, H_ - 3.0), (0, 0, 0)).visible_shadow = False
    fr = P.MB(); P.box(fr, (0, D_ / 2 - 0.12, H_ - 3.0), (22.6, 0.14, 5.8)); P.box(fr, (-3.0, D_ / 2 - 0.12, 3.15), (7.6, 0.14, 3.4)); fr.build("board_frames", [flat_mat("board_frame", "#2a2018", 0.5)], None)
    plane("watered_board", 7.2, 3.0, image_mat("watered_board", os.path.join(TEX, "watered_board.png"), 0.5, emit=0.6), (-3.0, D_ / 2 - 0.2, 3.15), (0, 0, 0)).visible_shadow = False
    plane("hall_clock", 1.6, 1.6, image_mat("clock", os.path.join(TEX, "clock.png"), 0.4), (6.5, D_ / 2 - 0.2, 3.6), (0, 0, 0))
    plane("quote_board_r", 14.0, 3.3, qb, (W_ / 2 - 0.06, 2.0, H_ - 2.6), (0, 0, -math.pi / 2)).visible_shadow = False
    plane("quote_board_l", 14.0, 3.3, qb, (-W_ / 2 + 0.06, 2.0, H_ - 2.6), (0, 0, math.pi / 2)).visible_shadow = False
    # the counter booths along the back wall: wood counter, terminals, phones, clerks' clutter
    case = P.MB(); keys = P.MB(); ph = P.MB(); cord = P.MB(); cnt = P.MB(); kk = 0
    P.box(cnt, (0, D_ / 2 - 0.9, 0.55), (W_ - 1, 0.9, 1.1), grain=0); P.box(cnt, (0, D_ / 2 - 0.9, 1.12), (W_ - 0.8, 1.05, 0.05), grain=0)
    for x in [-16 + 1.4 * k for k in range(23)]:
        crt_terminal(case, keys, (x, D_ / 2 - 0.85, 1.145), math.pi, k=kk % 8); kk += 1
        if kk % 2: desk_phone(ph, cord, (x + 0.55, D_ / 2 - 0.7, 1.145), math.pi, seed=kk)
    # two stepped trading pits behind the desks, hanging CRT clusters over them
    st = P.MB(); rl = P.MB()
    for pc in ((-8.5, 6.6), (8.0, 6.6)):
        trading_pit(pc, st, rl)
        P.tube(rl, (pc[0], pc[1], H_), (pc[0], pc[1], 4.3), 0.05, segs=8)
        for k in range(4):
            a = k * math.pi / 2 + 0.3; crt_terminal(case, keys, (pc[0] + 0.32 * math.cos(a), pc[1] + 0.32 * math.sin(a), 3.6), a + math.pi / 2, k=(k + int(pc[0])) % 8, s=1.6, keyboard=False)
    st.build("pit_steps", [P.tex_mat("pit_carpet", "rough_linen", "#7a2a2a", size=0.5, contrast=0.4, proj="BOX", rough=0.95), P.M_wood("pit_edge", "#5a3a24")], None, sharp=30)
    rl.build("pit_rails", [flat_mat("brass", "#c8a04a", 0.3, metal=1.0)], None)
    # trading desks: wood-laminate rows, two beige terminals per station, phones, paper piles, mugs, ashtrays, vinyl chairs
    desk_m = P.M_wood("desk_lam", "#a07850", tex="rough_wood", size=0.9, contrast=0.5); desk_b = flat_mat("desk_body", "#8a8070", 0.6)
    dt = P.MB(); db = P.MB(); ch = P.MB(); pp = P.MB(); mg = P.MB()
    rows = [(0.8, (-15.5, 15.5)), (-3.6, (-15.5, -3.0)), (-3.6, (8.5, 15.5))]
    for (ry, (xa, xb)) in rows:
        L_ = xb - xa; P.box(dt, ((xa + xb) / 2, ry, 0.74), (L_, 1.5, 0.04), grain=0); P.box(db, ((xa + xb) / 2, ry, 0.36), (L_ - 0.2, 0.25, 0.72))
        P.box(db, ((xa + xb) / 2, ry, 0.92), (L_, 0.06, 0.32))
        for side in (-1, 1):
            x = xa + 0.9
            while x < xb - 0.8:
                for j, dx in enumerate((-0.38, 0.38)):
                    crt_terminal(case, keys, (x + dx, ry + side * 0.36, 0.76), 0.0 if side < 0 else math.pi, k=(kk + j) % 8, s=0.95)
                desk_phone(ph, cord, (x + rng.uniform(0.55, 0.75), ry + side * 0.5, 0.76), 0.0 if side < 0 else math.pi, seed=kk)
                for _ in range(rng.randint(1, 3)):   # paper piles
                    hz = rng.uniform(0.02, 0.12); P.box(pp, (x + rng.uniform(-0.8, 0.8), ry + side * rng.uniform(0.3, 0.62), 0.76 + hz / 2), (0.28, 0.21, hz), M=Matrix.Rotation(0.0, 4, "Z"))
                P.lathe(mg, [(0, 0), (0.04, 0), (0.042, 0.1), (0, 0.1)], 12, M=Matrix.Translation((x - 0.78, ry + side * 0.45, 0.76)))
                cx_, cy_ = x + rng.uniform(-0.2, 0.2), ry + side * 1.3; rz_ = rng.uniform(-0.6, 0.6)   # chairs pushed back, knocked askew
                Mc = Matrix.Translation((cx_, cy_, 0)) @ Matrix.Rotation(rz_, 4, "Z")
                P.box(ch, (0, 0, 0.46), (0.5, 0.5, 0.1), M=Mc, bevel=0.03); P.box(ch, (0, side * 0.24, 0.85), (0.48, 0.08, 0.66), M=Mc, bevel=0.03); P.box(ch, (0, 0, 0.23), (0.06, 0.06, 0.46), M=Mc)
                P.box(ch, (0, 0, 0.03), (0.55, 0.08, 0.04), M=Mc); P.box(ch, (0, 0, 0.03), (0.08, 0.55, 0.04), M=Mc)
                x += 1.95; kk += 1
    dt.build("desk_tops", [desk_m], None); db.build("desk_bodies", [desk_b], None)
    ch.build("chairs", [flat_mat("vinyl", "#8a4a22", 0.4, coat=0.3)], None)
    pp.build("paper_piles", [image_mat("slip_pile", os.path.join(TEX, "slip_0.png"), 0.8)], None); mg.build("mugs", [flat_mat("mug", "#e8e0d0", 0.3, coat=0.4)], None)
    case.build("crt_cases", [flat_mat("beige_plastic", "#d8ccb0", 0.45, coat=0.15)], None); keys.build("keyboards", [flat_mat("key_plastic", "#c8bca0", 0.5)], None)
    ph.build("phones", [flat_mat("phone_plastic", "#2a2624", 0.35, coat=0.3)], None); cord.build("phone_cords", [flat_mat("phone_cord", "#1e1c1a", 0.4)], None)
    # square columns, wood-clad at the base, with a clock-and-quote panel
    cm_ = P.MB()
    for (x, y) in ((-6.0, 2.4), (6.0, 2.4), (-6.0, -6.0), (12.0, -6.0)):
        P.box(cm_, (x, y, H_ / 2), (0.9, 0.9, H_))
        for k in range(4):
            a = k * math.pi / 2; sp = crt_terminal(case, keys, (x + 0.55 * math.sin(a), y - 0.55 * math.cos(a), 2.6), a, k=(k + int(x)) % 8, s=1.3, keyboard=False)
    cm_.build("columns", [plaster], None)
    # papers EVERYWHERE: thousands of slips and balls on the floor, a flurry in the air, ticker tape strewn over it all
    cols = paper_kit()
    def floor_pt(r):
        x, y = r.uniform(-16.5, 16.5), r.uniform(-10.5, 10.0)
        return (x, y)
    scatter_papers(cols, 3200, floor_pt, rng)
    scatter_papers(cols, 260, lambda r: (r.gauss(0, 6), r.uniform(-7, 9)), rng, air=True)
    for k in range(26):   # ticker tape snaking across the floor and hanging off the desks
        x0, y0 = rng.uniform(-14, 14), rng.uniform(-8, 9); a = rng.uniform(0, 6.28); pts = []
        hang = rng.random() < 0.35
        for i in range(70):
            t = i / 69; a += rng.gauss(0, 0.25)
            x0 += 0.08 * math.cos(a); y0 += 0.08 * math.sin(a)
            z = (0.78 - 0.78 * min(1.0, t * 3)) if hang else 0.0
            pts.append((x0, y0, z + 0.003 + 0.01 * abs(math.sin(i * 0.5))))
        ticker_tape(pts, name="tape%d" % k)
    # the crash newspaper lying on the floor near the share table, another on a desk
    nm_ = image_mat("newspaper", os.path.join(TEX, "newspaper.png"), 0.8)
    plane("newspaper", 0.55, 0.7, nm_, (4.2, -6.3, 0.006), (-math.pi / 2, 0, 0.4)); plane("newspaper2", 0.55, 0.7, nm_, (-2.0, 0.6, 0.78), (-math.pi / 2, 0, -0.3))
    # the share stack on its own high table (the watering-can gag), with its placard: $100 A SHARE! (mostly water)
    stx, sty = 1.5, -4.5; tt = P.MB()
    P.lathe(tt, [(0, 0), (0.35, 0), (0.35, 0.03), (0.05, 0.05), (0.05, 0.76), (0.5, 0.76), (0.5, 0.8), (0, 0.8)], 32, M=Matrix.Translation((stx, sty, 0)))
    tt.build("stack_table", [P.M_wood("table_oak", "#8a5a34", tex="rough_wood", size=0.6)], None)
    stack = share_stack((stx, sty, 0.8), swell=stack_swell)
    asset("dl_ph_models/watering_can_metal_01", (stx + 0.65, sty - 0.25, 0.8), 2.6, 0.32)
    sg = P.MB(); P.tube(sg, (stx - 0.32, sty - 0.38, 0.8), (stx - 0.32, sty - 0.38, 1.15), 0.01, segs=6); sg.build("placard_stick", [flat_mat("brass", "#c8a04a", 0.3, metal=1.0)], None)
    plane("placard", 0.42, 0.25, image_mat("placard", os.path.join(TEX, "placard.png"), 0.6), (stx - 0.32, sty - 0.39, 1.2), (-0.15, 0, 0.25))
    haze((0, 0, H_ / 2), (W_ - 0.2, D_ - 0.2, H_ - 0.2), 0.0018, "#ece0c4", 0.5, name="smoke_haze")   # cigarette-smoke haze
    motes((-2, -3, 3), (20, 12, 5), 160, "#fff4dc", r=(0.002, 0.005), seed=8, emit=0.12)
    if burst:
        cm2 = [image_mat("cert%d" % k, os.path.join(TEX, "cert_%d.png" % k), 0.7) for k in range(4)]
        for k in range(160):
            x = stx + rng.gauss(0, 2.0); y = sty + rng.gauss(0, 1.6); z = 0.8 + abs(rng.gauss(0, 2.8))
            if burst_clear:
                c0 = Vector(burst_clear[:3]); c1 = Vector(burst_clear[3:6]); dv = c1 - c0; t = max(0.0, min(1.0, (Vector((x, y, z)) - c0).dot(dv) / dv.length_squared))
                if (Vector((x, y, z)) - (c0 + dv * t)).length < burst_clear[6]: continue
            plane("flyer", 0.3, 0.21, rng.choice(cm2), (x, y, z), (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)))
    return dict(key=key, gz=gz, sun=s, stack=stack, a=dict(stack=Vector((stx, sty, 0.8))))


# ============================================================== r3b: the trading floor v2 (purposeful, lit, a central post)
def scroll_mat(name, png, emit=2.0, speed=0.0, coat=0.6, rough=0.2):
    """an emissive image whose U scrolls with the frame (driver: location.x = frame * speed) - live tickers / charts"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap"); mp = N.new("ShaderNodeMapping"); Lk(uv.outputs["UV"], mp.inputs["Vector"])
    if speed:
        fc = mp.inputs["Location"].driver_add("default_value", 0); fc.driver.type = "SCRIPTED"; fc.driver.expression = "frame * %.5f" % speed
    t = N.new("ShaderNodeTexImage"); t.image = _img(png); t.extension = "REPEAT"; t.interpolation = "Cubic"; Lk(mp.outputs[0], t.inputs["Vector"])
    Lk(t.outputs["Color"], b.inputs["Base Color"]); Lk(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    return m


def band(name, c, r, z0, z1, mat, segs=96, rep=2.0):
    """an open cylinder band (outward faces) with U wrapping rep times round it"""
    me = bpy.data.meshes.new(name); V = []; Fc = []
    for i in range(segs + 1):
        a = 2 * math.pi * i / segs; V += [(c[0] + r * math.cos(a), c[1] + r * math.sin(a), z0), (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z1)]
    for i in range(segs): Fc.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    me.from_pydata(V, [], Fc); uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index; uv.data[li].uv = ((vi // 2) / segs * rep, vi % 2)
    me.materials.append(mat); o = link(bpy.data.objects.new(name, me)); o.visible_shadow = False
    return o


def terrazzo_floor(name="terrazzo"):
    """polished 1980s exchange floor: big two-tone tiles, terrazzo speckle, worn dull paths and scuffs, glossy where waxed"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
    def mix(a, b_, fac, mode="MIX"):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = mode
        Lk(fac, mx.inputs["Factor"]) if not isinstance(fac, float) else setattr(mx.inputs["Factor"], "default_value", fac)
        for sock, v in (("A_Color", a), ("B_Color", b_)):
            s = [x for x in mx.inputs if x.identifier == sock][0]
            Lk(v, s) if not isinstance(v, str) else setattr(s, "default_value", lin(v))
        return mx.outputs[2]
    tc = N.new("ShaderNodeTexCoord"); xyz = tc.outputs["Object"]
    br = N.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0; br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 0.9
    br.inputs["Row Height"].default_value = 0.9; br.inputs["Mortar Size"].default_value = 0.012; br.inputs["Mortar Smooth"].default_value = 0.2
    br.inputs["Color1"].default_value = lin("#cfc6ac"); br.inputs["Color2"].default_value = lin("#8a7f6a"); br.inputs["Mortar"].default_value = lin("#4a463c"); br.inputs["Bias"].default_value = -0.2
    Lk(xyz, br.inputs["Vector"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 70.0; Lk(xyz, vo.inputs["Vector"])
    sp = N.new("ShaderNodeMapRange"); sp.inputs["From Min"].default_value = 0.0; sp.inputs["From Max"].default_value = 0.14; sp.inputs["To Min"].default_value = 1.0; sp.inputs["To Max"].default_value = 0.0
    Lk(vo.outputs["Distance"], sp.inputs["Value"])
    c = mix(br.outputs["Color"], "#e8e0cc", sp.outputs["Result"])                      # pale chips
    vo2 = N.new("ShaderNodeTexVoronoi"); vo2.inputs["Scale"].default_value = 55.0; vo2.inputs["Randomness"].default_value = 1.0; Lk(xyz, vo2.inputs["Vector"])
    sp2 = N.new("ShaderNodeMapRange"); sp2.inputs["From Min"].default_value = 0.0; sp2.inputs["From Max"].default_value = 0.1; sp2.inputs["To Min"].default_value = 0.9; sp2.inputs["To Max"].default_value = 0.0
    Lk(vo2.outputs["Distance"], sp2.inputs["Value"]); c = mix(c, "#3a3630", sp2.outputs["Result"])   # dark chips
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 4.0; Lk(xyz, nz.inputs["Vector"])
    wr = N.new("ShaderNodeMapRange"); wr.inputs["From Min"].default_value = 0.45; wr.inputs["From Max"].default_value = 0.7; wr.inputs["To Max"].default_value = 0.45; Lk(nz.outputs["Fac"], wr.inputs["Value"])
    c = mix(c, "#8a8270", wr.outputs["Result"], "MULTIPLY")                              # worn, grubby traffic areas
    mpS = N.new("ShaderNodeMapping"); mpS.inputs["Scale"].default_value = (1.0, 14.0, 1.0); mpS.inputs["Rotation"].default_value = (0, 0, 0.5); Lk(xyz, mpS.inputs["Vector"])
    sc_ = N.new("ShaderNodeTexNoise"); sc_.inputs["Scale"].default_value = 3.0; sc_.inputs["Detail"].default_value = 2.0; Lk(mpS.outputs[0], sc_.inputs["Vector"])
    scr = N.new("ShaderNodeMapRange"); scr.inputs["From Min"].default_value = 0.62; scr.inputs["From Max"].default_value = 0.72; scr.inputs["To Max"].default_value = 0.5; Lk(sc_.outputs["Fac"], scr.inputs["Value"])
    c = mix(c, "#2e2a24", scr.outputs["Result"])                                         # shoe scuffs
    Lk(c, b.inputs["Base Color"])
    rr = N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.22; rr.inputs["To Max"].default_value = 0.6; Lk(nz.outputs["Fac"], rr.inputs["Value"])
    Lk(rr.outputs["Result"], b.inputs["Roughness"]); b.inputs["Coat Weight"].default_value = 0.1; b.inputs["Coat Roughness"].default_value = 0.06
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.003; Lk(br.outputs["Fac"], bp.inputs["Height"]); Lk(bp.outputs[0], b.inputs["Normal"])
    return m


def screen_pick(k):
    """desk screens: live scrolling charts, flashing headlines and quote terminals, mixed"""
    kind = k % 3
    if kind == 0: return scroll_mat("chart_%d" % (k % 4), os.path.join(TEX, "chart_%d.png" % (k % 4)), 2.2, speed=0.004 + 0.002 * (k % 3))
    if kind == 1: return scroll_mat("news_%d" % (k % 6), os.path.join(TEX, "news_%d.png" % (k % 6)), 2.2)
    return crt_mat(k % 8)


def trading_post(c, mb_case, mb_key, mb_ph, mb_cord, wood, top_m, dark_m, k0=0, SR=1.6, SZ=1.18):
    """the big central display, Wall Street style: a round wooden counter ringed with terminals, a column rising to two
    tiers of hanging screens, a scrolling LED ticker ring and the post's name sign on top.
    r3c (user 2026-11-29: "make the desk in the middle a lot bigger"): SR scales it out (1.6x wider), SZ up (moderately,
    so the big boards on the back wall still show over it)"""
    x, y = c; ct = P.MB(); tp = P.MB(); dk = P.MB(); T = Matrix.Translation((x, y, 0))
    P.lathe(ct, [(1.75 * SR, 0.0), (2.35 * SR, 0.0), (2.35 * SR, 1.02), (1.75 * SR, 1.02)], 72, M=T)
    P.lathe(tp, [(1.65 * SR, 1.02), (2.35 * SR + 0.15, 1.02), (2.35 * SR + 0.15, 1.08), (1.65 * SR, 1.08)], 72, M=T)
    P.lathe(dk, [(2.35 * SR - 0.02, 0.0), (2.35 * SR + 0.05, 0.0), (2.35 * SR + 0.05, 0.1), (2.35 * SR - 0.02, 0.1)], 72, M=T)   # kick plate
    for k in range(18):   # raised panel mouldings round the counter front
        a = 2 * math.pi * k / 18; px, py = x + (2.35 * SR + 0.01) * math.cos(a), y + (2.35 * SR + 0.01) * math.sin(a)
        P.box(tp, (0, 0, 0), (0.04, 1.2, 0.62), M=Matrix.Translation((px, py, 0.55)) @ Matrix.Rotation(a, 4, "Z"), bevel=0.015)
    P.tube(ct, (x, y, 0), (x, y, 7.4 * SZ), 0.5 * SR, segs=32)
    P.lathe(dk, [(0.0, 2.75 * SZ), (1.95 * SR, 2.75 * SZ), (2.05 * SR, 2.9 * SZ), (2.05 * SR, 3.55 * SZ), (0.0, 3.55 * SZ)], 72, M=T)   # tier-1 screen hood
    P.lathe(dk, [(0.0, 4.15 * SZ), (1.65 * SR, 4.15 * SZ), (1.75 * SR, 4.3 * SZ), (1.75 * SR, 4.9 * SZ), (0.0, 4.9 * SZ)], 72, M=T)     # tier-2 hood
    P.lathe(dk, [(0.0, 5.55 * SZ), (2.25 * SR, 5.55 * SZ), (2.25 * SR, 6.35 * SZ), (0.0, 6.35 * SZ)], 72, M=T)                          # ticker drum
    ct.build("post_counter", [wood], None, sharp=30); tp.build("post_top", [top_m], None, sharp=30); dk.build("post_hoods", [dark_m], None, sharp=30)
    band("post_ticker", (x, y), 2.25 * SR + 0.02, 5.62 * SZ, 6.28 * SZ, scroll_mat("ticker_band", os.path.join(TEX, "ticker_band.png"), 3.0, speed=0.0025), segs=160, rep=2.0)
    n1, n2, n3 = 18, 15, 22
    for i in range(n1):   # tier 1: big terminals hanging under the hood, tilted down at the crowd
        a = i * 2 * math.pi / n1; px, py = x + 1.72 * SR * math.cos(a), y + 1.72 * SR * math.sin(a)
        crt_terminal(mb_case, mb_key, (px, py, 2.12 * SZ), a + math.pi / 2, s=1.55 * 1.2, keyboard=False, scr=screen_pick(k0 + i))
    for i in range(n2):   # tier 2
        a = i * 2 * math.pi / n2 + 0.3; px, py = x + 1.45 * SR * math.cos(a), y + 1.45 * SR * math.sin(a)
        crt_terminal(mb_case, mb_key, (px, py, 3.62 * SZ), a + math.pi / 2, s=1.3 * 1.2, keyboard=False, scr=screen_pick(k0 + 30 + i))
    for i in range(n3):   # counter terminals facing the brokers, phones between them
        a = i * 2 * math.pi / n3 + 0.12; px, py = x + (2.05 * SR + 0.1) * math.cos(a), y + (2.05 * SR + 0.1) * math.sin(a)
        crt_terminal(mb_case, mb_key, (px, py, 1.08), a + math.pi / 2, s=0.85, scr=screen_pick(k0 + 60 + i))
        if i % 2: desk_phone(mb_ph, mb_cord, (x + (2.15 * SR + 0.1) * math.cos(a + 0.13), y + (2.15 * SR + 0.1) * math.sin(a + 0.13), 1.08), a + math.pi / 2, seed=k0 + i)
    sm = image_mat("post_sign", os.path.join(TEX, "post_sign.png"), 0.4, emit=0.5)
    for i in range(4):
        a = i * math.pi / 2; plane("post_sign", 3.0 * SR, 0.75 * SR, sm, (x + 1.0 * SR * math.cos(a - math.pi / 2), y + 1.0 * SR * math.sin(a - math.pi / 2), 6.35 * SZ + 0.5 * SR), (0, 0, a))
    for i in range(4):   # warm spots pooling on the post from the ceiling
        a = i * math.pi / 2 + math.pi / 4; ld = bpy.data.lights.new("post_spot", "SPOT"); ld.energy = 3600; ld.color = lin("#ffd8a0")[:3]; ld.spot_size = math.radians(44); ld.spot_blend = 0.5; ld.shadow_soft_size = 0.3
        o = link(bpy.data.objects.new("post_spot", ld)); o.location = (x + 5.6 * math.cos(a), y + 5.6 * math.sin(a), 13.0)
        d = Vector((x, y, 1.2)) - o.location; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("-Z", "Y")


def build_exchange(seed=8, cam=None, stack_swell=0.0, burst=False, burst_clear=None):
    """S8 r3b (user: "should be better... looks messy, not like things have a purpose; screens with moving graphs and headlines;
    the ground needs more texture and more dynamic light; a big stock display in the middle like an actual Wall Street floor"):
    a tall 1980s exchange hall - polished terrazzo, tall windows throwing sun shafts through the cigarette haze, a central
    trading post (ring of terminals, two tiers of hanging screens, a scrolling ticker ring), two stepped pits, orderly desk
    rows along the walls (live charts, headlines, phones), the LED board and the WATERED STOCK explainer on the back wall
    with a headline crawl under it. Paper drifts where the trading happens, not everywhere."""
    gz = lambda x, y: 0.0; rng = random.Random(seed)
    sky("kloofendal_48d_partly_cloudy_puresky_4k.hdr", 0.8, sky_only=(0.8, 0.3), sun_az=180, sat=1.0)
    s = sun(160, 30, 35.0, "#ffd8a0", angle=0.5); key = key_from_sun(s, 30, (0, 0, 2))
    W_, D_, H_ = 34.0, 22.0, 15.0   # r3c: taller, so the big boards hang above the bigger post
    PC_ = (0.0, 5.2)               # the post sits further back now it is bigger
    fl = bpy.data.meshes.new("floor"); fl.from_pydata([(-W_ / 2, -D_ / 2, 0), (W_ / 2, -D_ / 2, 0), (W_ / 2, D_ / 2, 0), (-W_ / 2, D_ / 2, 0)], [], [(0, 1, 2, 3)])
    fl.materials.append(terrazzo_floor()); link(bpy.data.objects.new("floor", fl))   # in XY so the tile/terrazzo coords lie flat
    for (sx, sy) in ((2.0, -2.0), (-3.5, -0.5), (5.5, 0.5), (-1.0, -6.0)):   # warm pools of light over the brokers' floor
        ld = bpy.data.lights.new("floor_spot", "SPOT"); ld.energy = 4500; ld.color = lin("#ffe0b0")[:3]; ld.spot_size = math.radians(32); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.25
        o = link(bpy.data.objects.new("floor_spot", ld)); o.location = (sx, sy, 11.5); o.rotation_euler = (0, 0, 0)
    wood = P.M_wood("wainscot", "#5a361e", tex="rough_wood", size=1.2, contrast=0.7, mottle=0.3)
    plaster = P.tex_mat("hall_plaster", "white_plaster_rough_01", "#d4c6a6", size=3.0, contrast=0.35, proj="BOX", rough=0.9)
    wl = P.MB(); pl = P.MB()
    for (c_, sz) in (((0, D_ / 2 + 0.3), (W_, 0.6)), ((W_ / 2 + 0.3, 0), (0.6, D_)), ((-W_ / 2 - 0.3, 0), (0.6, D_)), ((0, -D_ / 2 - 0.3), (W_, 0.6))):
        P.box(wl, (c_[0], c_[1], 1.4), (sz[0] + 0.12, sz[1] + 0.12, 2.8), grain=0)
    # walls above the wainscot; the LEFT wall is piers between four tall windows (the sun comes through them)
    P.box(pl, (0, D_ / 2 + 0.3, 2.8 + (H_ - 2.8) / 2), (W_, 0.6, H_ - 2.8)); P.box(pl, (W_ / 2 + 0.3, 0, 2.8 + (H_ - 2.8) / 2), (0.6, D_, H_ - 2.8))
    P.box(pl, (0, -D_ / 2 - 0.3, 2.8 + (H_ - 2.8) / 2), (W_, 0.6, H_ - 2.8))
    win_y = [-7.5, -2.5, 2.5, 7.5]; ww_, wz0, wz1 = 2.6, 4.2, 10.6
    P.box(pl, (-W_ / 2 - 0.3, 0, (2.8 + wz0) / 2), (0.6, D_, wz0 - 2.8)); P.box(pl, (-W_ / 2 - 0.3, 0, (wz1 + H_) / 2), (0.6, D_, H_ - wz1))
    edges = [-D_ / 2] + [v for y in win_y for v in (y - ww_ / 2, y + ww_ / 2)] + [D_ / 2]
    for a_, b_ in zip(edges[0::2], edges[1::2]): P.box(pl, (-W_ / 2 - 0.3, (a_ + b_) / 2, (wz0 + wz1) / 2), (0.6, b_ - a_, wz1 - wz0))
    wl.build("wainscot", [wood], None, sharp=30); pl.build("upper_walls", [plaster], None, sharp=30)
    wf = P.MB()   # window frames + mullions (cast the striped shadows into the shafts)
    for y in win_y:
        for dz in (wz0, wz1, (wz0 + wz1) / 2): P.box(wf, (-W_ / 2 - 0.05, y, dz), (0.16, ww_, 0.12))
        for dy in (-ww_ / 2, 0.0, ww_ / 2): P.box(wf, (-W_ / 2 - 0.05, y + dy, (wz0 + wz1) / 2), (0.16, 0.1, wz1 - wz0))
        for k in range(1, 6): P.box(wf, (-W_ / 2 - 0.05, y, wz0 + k * (wz1 - wz0) / 6), (0.08, ww_, 0.04))
    wf.build("window_frames", [flat_mat("win_frame", "#3a2a1e", 0.5)], None)
    # ceiling: coffered plaster with a grid of dimmed fluorescent troffers
    ct = P.MB(); P.box(ct, (0, 0, H_ + 0.05), (W_ + 1, D_ + 1, 0.1)); ct.build("ceiling", [P.tex_mat("ceiling_tile", "white_plaster_rough_01", "#d8d2c0", size=0.6, contrast=0.4, proj="BOX")], None)
    tr = P.MB(); bm_ = P.MB()
    for x in range(-14, 15, 4):
        for y in range(-8, 10, 4): P.box(tr, (x, y, H_ - 0.02), (1.2, 0.6, 0.03))
    for x in range(-16, 17, 4): P.box(bm_, (x, 0, H_ - 0.25), (0.35, D_, 0.5))
    tr.build("troffers", [flat_mat("fluoro", "#f2f6ea", emit=1.4)], None); bm_.build("ceiling_beams", [plaster], None)
    for y in (-6, 0, 6):
        ld = bpy.data.lights.new("fluoro_area", "AREA"); ld.shape = "RECTANGLE"; ld.size = W_ - 4; ld.size_y = 3.0; ld.energy = 500; ld.color = lin("#eef0e4")[:3]
        o = link(bpy.data.objects.new("fluoro_area", ld)); o.location = (0, y, H_ - 0.4)
    # back wall: the LED quote board, the headline crawl, the WATERED STOCK explainer and the clock
    qb = image_mat("quote_board", os.path.join(TEX, "quote_board.png"), 0.3, emit=2.6)
    plane("quote_board", 24.0, 5.7, qb, (0.0, D_ / 2 - 0.22, H_ - 3.5), (0, 0, 0)).visible_shadow = False
    crawl = plane("headline_crawl", 28.0, 0.7, scroll_mat("headline_crawl", os.path.join(TEX, "headline_crawl.png"), 3.0, speed=0.0018), (0.0, D_ / 2 - 0.22, H_ - 7.0), (0, 0, 0))
    crawl.visible_shadow = False
    for poly in crawl.data.polygons:   # repeat the crawl texture along its length
        for li in poly.loop_indices: crawl.data.uv_layers[0].data[li].uv.x *= 0.9
    fr = P.MB(); P.box(fr, (0, D_ / 2 - 0.12, H_ - 3.5), (24.6, 0.14, 6.3)); P.box(fr, (0, D_ / 2 - 0.12, H_ - 7.0), (28.4, 0.14, 0.95))
    P.box(fr, (-10.6, D_ / 2 - 0.12, 6.6), (7.6, 0.14, 3.4))
    for cx_ in (10.6,): P.box(fr, (cx_, D_ / 2 - 0.12, 6.6), (6.6, 0.14, 3.6))
    fr.build("board_frames", [flat_mat("board_frame", "#2a2018", 0.5)], None)
    plane("watered_board", 7.2, 3.0, image_mat("watered_board", os.path.join(TEX, "watered_board.png"), 0.5, emit=0.7), (-10.6, D_ / 2 - 0.2, 6.6), (0, 0, 0)).visible_shadow = False
    # r3c (user: "in the back have all the graphs and stuff"): a big live chart wall right of the explainer
    plane("chart_wall", 6.2, 3.2, scroll_mat("chart_wall", os.path.join(TEX, "chart_1.png"), 2.2, speed=0.004), (10.6, D_ / 2 - 0.2, 6.6), (0, 0, 0)).visible_shadow = False
    plane("hall_clock", 1.6, 1.6, image_mat("clock", os.path.join(TEX, "clock.png"), 0.4), (-5.6, D_ / 2 - 0.2, 6.6), (0, 0, 0))
    plane("quote_board_r", 14.0, 3.3, qb, (W_ / 2 - 0.06, 2.0, H_ - 3.2), (0, 0, -math.pi / 2)).visible_shadow = False
    case = P.MB(); keys = P.MB(); ph = P.MB(); cord = P.MB()
    # the central trading post + two stepped pits either side
    trading_post(PC_, case, keys, ph, cord, P.M_wood("post_wood", "#6a3e22", tex="rough_wood", size=0.8, contrast=0.6),
                 flat_mat("formica", "#e8dcc0", 0.35, coat=0.3), flat_mat("post_dark", "#2c2a2e", 0.45, coat=0.2))
    st = P.MB(); rl = P.MB()
    for pc in ((-10.0, 6.4), (10.0, 6.4)):
        trading_pit(pc, st, rl)
        P.tube(rl, (pc[0], pc[1], H_), (pc[0], pc[1], 4.6), 0.05, segs=8)
        for k in range(4):
            a = k * math.pi / 2 + 0.3; crt_terminal(case, keys, (pc[0] + 0.32 * math.cos(a), pc[1] + 0.32 * math.sin(a), 3.9), a + math.pi / 2, s=1.6, keyboard=False, scr=screen_pick(int(pc[0]) + 40 + k))
    st.build("pit_steps", [P.tex_mat("pit_carpet", "rough_linen", "#7a2a2a", size=0.5, contrast=0.4, proj="BOX", rough=0.95), P.M_wood("pit_edge", "#5a3a24")], None, sharp=30)
    rl.build("pit_rails", [flat_mat("brass", "#c8a04a", 0.3, metal=1.0)], None)
    # orderly desk rows along both side walls: three screens per station (two on the desk, one on the shelf), a phone, tidy stacks
    desk_m = P.M_wood("desk_lam", "#9a7450", tex="rough_wood", size=0.9, contrast=0.5); desk_b = flat_mat("desk_body", "#7a7266", 0.6)
    dt = P.MB(); db = P.MB(); ch = P.MB(); pp = P.MB(); mg = P.MB(); kk = 0
    for (xr, sg) in ((-15.4, 1), (15.4, -1)):
        yaw = math.pi / 2 if sg > 0 else -math.pi / 2
        P.box(dt, (xr, -3.6, 0.74), (1.4, 12.0, 0.05), grain=0); P.box(db, (xr - sg * 0.3, -3.6, 0.37), (0.6, 11.8, 0.74))
        P.box(db, (xr - sg * 0.55, -3.6, 1.25), (0.25, 12.0, 1.0)); P.box(dt, (xr - sg * 0.35, -3.6, 1.32), (0.6, 12.0, 0.04), grain=0)   # riser + screen shelf
        for y in [-9.0 + 1.5 * j for j in range(8)]:
            for dy in (-0.36, 0.36): crt_terminal(case, keys, (xr - sg * 0.12, y + dy, 0.765), yaw, s=0.9, scr=screen_pick(kk)); kk += 1
            crt_terminal(case, keys, (xr - sg * 0.35, y, 1.34), yaw, s=0.9, keyboard=False, scr=screen_pick(kk)); kk += 1
            desk_phone(ph, cord, (xr + sg * 0.25, y + 0.68, 0.765), yaw - math.pi / 2 * sg * 0, seed=kk)
            hz = rng.uniform(0.03, 0.09); P.box(pp, (xr + sg * 0.42, y - 0.6, 0.765 + hz / 2), (0.21, 0.28, hz))
            P.lathe(mg, [(0, 0), (0.04, 0), (0.042, 0.1), (0, 0.1)], 12, M=Matrix.Translation((xr + sg * 0.5, y + 0.25, 0.765)))
            Mc = Matrix.Translation((xr + sg * 1.25, y + rng.uniform(-0.2, 0.2), 0)) @ Matrix.Rotation(rng.uniform(-0.5, 0.5) + yaw, 4, "Z")
            P.box(ch, (0, 0, 0.46), (0.5, 0.5, 0.1), M=Mc, bevel=0.03); P.box(ch, (0, -0.24, 0.85), (0.48, 0.08, 0.66), M=Mc, bevel=0.03); P.box(ch, (0, 0, 0.23), (0.06, 0.06, 0.46), M=Mc)
            P.box(ch, (0, 0, 0.03), (0.55, 0.08, 0.04), M=Mc); P.box(ch, (0, 0, 0.03), (0.08, 0.55, 0.04), M=Mc)
    dt.build("desk_tops", [desk_m], None); db.build("desk_bodies", [desk_b], None)
    ch.build("chairs", [flat_mat("vinyl", "#8a4a22", 0.4, coat=0.3)], None)
    pp.build("paper_piles", [image_mat("slip_pile", os.path.join(TEX, "slip_0.png"), 0.8)], None); mg.build("mugs", [flat_mat("mug", "#e8e0d0", 0.3, coat=0.4)], None)
    # two columns with clock-and-quote CRT capitals
    cm_ = P.MB()
    for (x, y) in ((-6.5, -6.2), (8.5, -6.2)):
        P.box(cm_, (x, y, H_ / 2), (0.9, 0.9, H_))
        for k in range(4):
            a = k * math.pi / 2; crt_terminal(case, keys, (x + 0.55 * math.sin(a), y - 0.55 * math.cos(a), 2.7), a, s=1.3, keyboard=False, scr=screen_pick(90 + k + int(x)))
    cm_.build("columns", [plaster], None)
    case.build("crt_cases", [flat_mat("beige_plastic", "#d8ccb0", 0.45, coat=0.15)], None); keys.build("keyboards", [flat_mat("key_plastic", "#c8bca0", 0.5)], None)
    ph.build("phones", [flat_mat("phone_plastic", "#2a2624", 0.35, coat=0.3)], None); cord.build("phone_cords", [flat_mat("phone_cord", "#1e1c1a", 0.4)], None)
    # paper drifts where the trading happens: rings round the post and the pits, a trail along the brokers' aisle, light elsewhere
    cols = paper_kit()
    hot = [(PC_, 4.1, 1.6, 1.0), ((-10.0, 6.4), 3.9, 1.4, 0.8), ((10.0, 6.4), 3.9, 1.4, 0.8), ((1.5, -2.0), 0.0, 3.2, 0.7)]
    def floor_pt(r):
        x, y = r.uniform(-16.5, 16.5), r.uniform(-10.5, 10.0)
        w = 0.06 + sum(a * math.exp(-((math.hypot(x - c[0], y - c[1]) - rr) / sd) ** 2) for (c, rr, sd, a) in hot)
        if cam is not None and math.hypot(x - cam.location.x, y - cam.location.y) < 1.2: return None
        return (x, y) if r.random() < w else None
    scatter_papers(cols, 1500, floor_pt, rng)
    scatter_papers(cols, 50, lambda r: (r.gauss(0.5, 3.0), r.gauss(1.0, 2.5)), rng, air=True)   # a few slips flung up at the post
    for k in range(9):   # ticker tape spilling from the post's printers across the floor
        a = k * 2 * math.pi / 9 + rng.uniform(-0.2, 0.2); x0, y0 = PC_[0] + 3.85 * math.cos(a), PC_[1] + 3.85 * math.sin(a); pts = []
        for i in range(60):
            t = i / 59; a += rng.gauss(0, 0.12); x0 += 0.09 * math.cos(a); y0 += 0.09 * math.sin(a)
            pts.append((x0, y0, max(0.003, 1.05 * (1 - min(1.0, t * 5))) + 0.008 * abs(math.sin(i * 0.5))))
        ticker_tape(pts, name="tape%d" % k)
    nm_ = image_mat("newspaper", os.path.join(TEX, "newspaper.png"), 0.8)
    plane("newspaper", 0.55, 0.7, nm_, (4.2, -6.3, 0.006), (-math.pi / 2, 0, 0.4)); plane("newspaper2", 0.55, 0.7, nm_, (-1.6, 0.2, 0.006), (-math.pi / 2, 0, -0.9))
    # the share stack on its own high table (the watering-can gag), with its placard: $100 A SHARE! (mostly water)
    stx, sty = 1.5, -4.5; tt = P.MB()
    P.lathe(tt, [(0, 0), (0.35, 0), (0.35, 0.03), (0.05, 0.05), (0.05, 0.76), (0.5, 0.76), (0.5, 0.8), (0, 0.8)], 32, M=Matrix.Translation((stx, sty, 0)))
    tt.build("stack_table", [P.M_wood("table_oak", "#8a5a34", tex="rough_wood", size=0.6)], None)
    stack = share_stack((stx, sty, 0.8), swell=stack_swell)
    asset("dl_ph_models/watering_can_metal_01", (stx + 0.65, sty - 0.25, 0.8), 2.6, 0.32)
    sg_ = P.MB(); P.tube(sg_, (stx - 0.32, sty - 0.38, 0.8), (stx - 0.32, sty - 0.38, 1.15), 0.01, segs=6); sg_.build("placard_stick", [flat_mat("brass", "#c8a04a", 0.3, metal=1.0)], None)
    plane("placard", 0.42, 0.25, image_mat("placard", os.path.join(TEX, "placard.png"), 0.6), (stx - 0.32, sty - 0.39, 1.2), (-0.15, 0, 0.25))
    haze((0, 0, H_ / 2), (W_ - 0.2, D_ - 0.2, H_ - 0.2), 0.02, "#efe2c8", 0.72, name="smoke_haze")   # cigarette haze: the sun shafts show in it
    motes((-4, 0, 4), (22, 16, 7), 260, "#fff4dc", r=(0.002, 0.006), seed=8, emit=0.15)
    # r3c (user: "I like the lights shining through, just add a bit of the dust there"): dust hanging in the window
    # shafts - barely self-lit, so it only sparkles where the sun catches it
    motes((-9.5, 0, 5.0), (15, 20, 9), 6000, "#fff0d0", r=(0.003, 0.008), seed=9, emit=0.02, name="shaft_dust")
    haze((-11.5, 0, 6.0), (11, D_ - 1, 11), 0.012, "#f4e6cc", 0.8, name="shaft_haze")   # a touch more haze in the window side
    if burst:
        cm2 = [image_mat("cert%d" % k, os.path.join(TEX, "cert_%d.png" % k), 0.7) for k in range(4)]
        for k in range(160):
            x = stx + rng.gauss(0, 2.0); y = sty + rng.gauss(0, 1.6); z = 0.8 + abs(rng.gauss(0, 2.8))
            if burst_clear:
                c0 = Vector(burst_clear[:3]); c1 = Vector(burst_clear[3:6]); dv = c1 - c0; t = max(0.0, min(1.0, (Vector((x, y, z)) - c0).dot(dv) / dv.length_squared))
                if (Vector((x, y, z)) - (c0 + dv * t)).length < burst_clear[6]: continue
            plane("flyer", 0.3, 0.21, rng.choice(cm2), (x, y, z), (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)))
    return dict(key=key, gz=gz, sun=s, stack=stack, a=dict(stack=Vector((stx, sty, 0.8))))


def sky_card_outside():
    """a bright street beyond the windows (blurred by DOF): a plane of sunny facades"""
    m = P.tex_mat("street_out", "castle_brick_01", "#d8a888", size=2.0, contrast=0.3)
    mb = P.MB(); P.box(mb, (-30, 0, 10), (1, 60, 20), grain=2); mb.build("street_facade", [m], None)


def share_stack(c, swell=0.0, n=38, seed=2):
    """a stack of share certificates (edges visible), the top one face up; swell puffs the stack into a pillow"""
    x, y, z = c; rng = random.Random(seed); root = P._root("shares", (x, y, z))
    side = bpy.data.materials.new("paper_edge"); side.use_nodes = True; b = side.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lin("#e8dcc0"); b.inputs["Roughness"].default_value = 0.8
    tops = [image_mat("cert_top%d" % k, os.path.join(TEX, "cert_%d.png" % k), 0.7) for k in range(4)]
    th = 0.0045 * (1 + 2.5 * swell); zz = 0.0
    for k in range(n):
        mb = P.MB(); w, d = 0.36, 0.25
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=12, y_segments=8, size=0.5)
        for v in bm.verts:
            u, vv = v.co.x * 2, v.co.y * 2; bulge = swell * 0.02 * (1 - u * u) * (1 - vv * vv) * (math.sin(k / n * math.pi))
            v.co = Vector((u * w / 2, vv * d / 2, bulge))
        res = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=th)
        me = bpy.data.meshes.new("cert"); bm.to_mesh(me); bm.free()
        uv = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co.x / w + 0.5, co.y / d + 0.5)
        me.materials.append(rng.choice(tops)); me.materials.append(side)
        for poly in me.polygons: poly.material_index = 0 if abs(poly.normal.z) > 0.7 else 1
        o = link(bpy.data.objects.new("cert", me)); o.parent = root
        o.location = (rng.uniform(-0.012, 0.012) * (1 + 4 * swell), rng.uniform(-0.012, 0.012) * (1 + 4 * swell), zz); o.rotation_euler.z = rng.uniform(-0.05, 0.05) * (1 + 3 * swell)
        zz += th + swell * 0.006
    return root


def build_belly(seed=6, cam=None, on_road=True):
    """S9: the stylised cutaway - a big bloated toon cow with a glass porthole in its belly showing the water tank inside
    (sloshing surface, bubbles), a brass gauge on its flank reading 80 LBS. r2: it stands on the road among the herd
    (the camera pushes into it from shot 22 - no cut, and the frame stays busy); on_road=False = the old warm studio"""
    if on_road:
        W_ = build_road(herd_n=24, herd_y0=4.5, herd_y1=30.0, cam=cam, seed=11)
        gz = W_["gz"]; key = W_["key"]
        ld = bpy.data.lights.new("softbox", "AREA"); ld.energy = 900; ld.size = 5; ld.color = lin("#fff0dc")[:3]
        so = link(bpy.data.objects.new("softbox", ld)); so.location = (-4, -8, 6); so.rotation_euler = (math.radians(55), 0, math.radians(-28))
    else:
        gz = lambda x, y: 0.0
        w = bpy.data.worlds.new("studio"); bpy.context.scene.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = lin("#f0c890"); bg.inputs["Strength"].default_value = 0.5
        fm = bpy.data.materials.new("studio_floor"); fm.use_nodes = True; nt = fm.node_tree; N = nt.nodes; Lk = nt.links.new; b = N["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.9
        gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 18, 1 / 18, 1); tc = N.new("ShaderNodeTexCoord")
        Lk(tc.outputs["Object"], mp.inputs["Vector"]); Lk(mp.outputs[0], gr.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = lin("#c88a4a"); cr.color_ramp.elements[1].color = lin("#f8d8a8"); Lk(gr.outputs["Fac"], cr.inputs[0]); Lk(cr.outputs[0], b.inputs["Base Color"])
        bpy.ops.mesh.primitive_plane_add(size=200); fl = bpy.context.active_object; fl.data.materials.append(fm)
        # cyc backdrop
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=22, depth=30, location=(0, 0, 15)); cy = bpy.context.active_object
        bm_ = flat_mat("backdrop", "#f2c48c", 0.95); cy.data.materials.append(bm_)
        for p in cy.data.polygons: p.use_smooth = True
        ld = bpy.data.lights.new("softbox", "AREA"); ld.energy = 2600; ld.size = 6; ld.color = lin("#fff0dc")[:3]
        so = link(bpy.data.objects.new("softbox", ld)); so.location = (-5, -9, 8); so.rotation_euler = (math.radians(50), 0, math.radians(-30))
        ld2 = bpy.data.lights.new("rim", "AREA"); ld2.energy = 1200; ld2.size = 4; ld2.color = lin("#ffd8a8")[:3]
        ro = link(bpy.data.objects.new("rim", ld2)); ro.location = (6, 6, 5); ro.rotation_euler = (math.radians(-60), 0, math.radians(140))
        key = empty("fire_key", (-5, -9, 8))
    arm = TC.make_cow(seed=seed, at=(0, 0, 0), yaw=0.0, action="Idle", frame=10, bloat=0.6, head_scale=1.35, scale=1.0)   # 0.6 of the r2 barrel = the size the porthole was built for
    for o in [o for o in bpy.data.objects if o.parent == arm or o == arm]:
        pass
    bpy.context.scene.frame_set(10)
    # the belly window: an ellipse of glass on the near (-y) flank, water inside, a brass rim
    bc = Vector((0.0, -0.72, 0.95))
    # the stomach: a pink-red lining (back half only, so the window looks into it) holding clear blue water
    tank = flat_mat("belly_water", "#5aaee8", 0.12, emit=0.3, coat=0.9)
    bg_ = point((0.0, -0.1, 1.12), 45, "#ffd8c8", radius=0.08, name="belly_glow"); bg_.visible_camera = bg_.visible_transmission = bg_.visible_glossy = False   # light inside the stomach so the lining and water read
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.5, location=(0, -0.25, 0.92)); ln_ = bpy.context.active_object; ln_.scale = (1.62, 1.05, 0.82)
    bml = bmesh.new(); bml.from_mesh(ln_.data); bmesh.ops.delete(bml, geom=[v for v in bml.verts if v.co.y < -0.12], context="VERTS"); bml.to_mesh(ln_.data); bml.free()
    for p in ln_.data.polygons: p.use_smooth = True
    ln_.data.materials.append(flat_mat("stomach_lining", "#c85a68", 0.35, coat=0.5))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.5, location=(0, -0.25, 0.92)); wt = bpy.context.active_object; wt.scale = (1.5, 0.95, 0.62)
    wt.data.materials.append(tank)
    for p in wt.data.polygons: p.use_smooth = True
    # cut the top of the water ball flat at the water line (a sloshing surface)
    me = wt.data
    for v in me.vertices:
        wz = 0.18 + 0.03 * math.sin(v.co.x * 9)
        if v.co.z > wz: v.co.z = wz
    gl = bpy.data.materials.new("porthole_glass"); gl.use_nodes = True; gb = gl.node_tree.nodes["Principled BSDF"]
    gb.inputs["Base Color"].default_value = (1, 1, 1, 1); gb.inputs["Roughness"].default_value = 0.0; gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["IOR"].default_value = 1.05
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.62, depth=0.04, location=bc, rotation=(math.pi / 2, 0, 0)); ph = bpy.context.active_object; ph.scale = (1.25, 0.85, 1); ph.data.materials.append(gl)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.05, location=bc, rotation=(math.pi / 2, 0, 0)); rim = bpy.context.active_object; rim.scale = (1.25, 0.85, 1)
    rim.data.materials.append(flat_mat("brass_rim", "#c09040", 0.25, metal=1.0)); TC.add_ink(rim, 0.012)
    for k in range(10):   # rivets
        a = 2 * math.pi * k / 10; bpy.ops.mesh.primitive_uv_sphere_add(radius=0.025, location=bc + Vector((0.62 * 1.25 * math.cos(a), -0.05, 0.62 * 0.85 * math.sin(a))))
        bpy.context.active_object.data.materials.append(bpy.data.materials["brass_rim"])
    # hole: make the cow body transparent inside the porthole ellipse (a holdout-free cutaway: mix to transparent in the coat)
    for m in bpy.data.materials:
        if m.name.startswith("coat_") and m.node_tree:
            nt = m.node_tree; N = nt.nodes; Lk = nt.links.new; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); src = out.inputs["Surface"].links[0].from_socket
            g = N.new("ShaderNodeNewGeometry"); sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; Lk(g.outputs["Position"], sub.inputs[0]); sub.inputs[1].default_value = tuple(bc)
            sc_ = N.new("ShaderNodeVectorMath"); sc_.operation = "MULTIPLY"; sc_.inputs[1].default_value = (1 / (0.6 * 1.25), 0.0, 1 / (0.6 * 0.85)); Lk(sub.outputs[0], sc_.inputs[0])
            ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; Lk(sc_.outputs[0], ln.inputs[0])
            yy = N.new("ShaderNodeSeparateXYZ"); Lk(g.outputs["Position"], yy.inputs[0])
            side = N.new("ShaderNodeMath"); side.operation = "LESS_THAN"; side.inputs[1].default_value = -0.2; Lk(yy.outputs["Y"], side.inputs[0])
            inr = N.new("ShaderNodeMath"); inr.operation = "LESS_THAN"; inr.inputs[1].default_value = 1.0; Lk(ln.outputs["Value"], inr.inputs[0])
            mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; Lk(side.outputs[0], mu.inputs[0]); Lk(inr.outputs[0], mu.inputs[1])
            tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); Lk(mu.outputs[0], ms.inputs[0]); Lk(src, ms.inputs[1]); Lk(tr.outputs[0], ms.inputs[2]); Lk(ms.outputs[0], out.inputs["Surface"])
    # (the pink stomach lining is built with the water above: back half only, so it never covers the window)
    bubm = flat_mat("bubble", "#eaf6ff", 0.02); bubm.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.9
    grains("bubbles", lambda r: (r.uniform(-0.6, 0.6), r.uniform(-0.6, -0.3), r.uniform(0.6, 1.08)), 60, (0.01, 0.03), 4, bubm)
    # the gauge on the flank, above the porthole
    gc = Vector((0.75, -0.95, 1.55))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.2, depth=0.06, location=gc, rotation=(math.pi / 2, 0, 0)); gb_ = bpy.context.active_object
    gb_.data.materials.append(bpy.data.materials["brass_rim"]); TC.add_ink(gb_, 0.01)
    gface = plane("gauge_face", 0.36, 0.36, image_mat("gauge", os.path.join(TEX, "gauge.png"), 0.2, alpha=True, coat=1.0), gc + Vector((0, -0.032, 0)), (0, 0, 0))
    P.MB()
    pipe = P.MB(); P.sweep(pipe, [gc + Vector((0, 0.02, -0.2)), gc + Vector((0, 0.05, -0.45)), bc + Vector((0.5, 0.05, 0.3))], 0.02, segs=8); pipe.build("gauge_pipe", [bpy.data.materials["brass_rim"]], None)
    return dict(key=key, gz=gz, cow=arm, a=dict(window=bc, gauge=gc))


SETS = dict(corral=build_corral, river=build_river, market=build_market, road=build_road, exchange=build_exchange, belly=build_belly)
