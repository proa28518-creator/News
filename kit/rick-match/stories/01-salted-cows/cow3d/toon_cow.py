"""01 salted cows: the 3D toon longhorn (user 2026-11-28: his horse is 3D - a toon-shaded model with an ink outline,
flat white googly eyes, a soft gradient coat). Built from the free CC0 Quaternius animated cow (rig + 13 actions:
Walk, Gallop, Eating, Idle_Headlow (drinking), Idle, Death, Jump ...), restyled:
  - smooth (subdivided) body, coat painted per vertex from REST positions so patches never swim
  - inverted-hull ink outline (Solidify, flipped) on body, eyes and horns
  - big googly eyes and long sweeping longhorn horns, parented to the Head bone
  - shape keys: 'bloat' (belly swells into a round barrel - the water) and 'skinny' (belly tucked, ribs in)
make_cow(seed, at, yaw, action, frame, bloat, skinny, tail_up) -> the armature; every cow gets its own coat/horns.
Test: blender -b -P toon_cow.py -- --test OUT.png [--samples N]"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
GLB = os.path.join(ROOT, "assets", "dl_cow", "quaternius_cow.glb")
LENGTH = 2.5   # nose-to-rump metres
RIB_UC, RIB_UR, RIB_ZC, RIB_ZR, RIB_SP = 0.12, 0.42, -0.02, 0.22, 0.05   # r3b rib cage oval (u along the body, z below the spine) + rib spacing

COATS = [  # base, patch, nose, socks
    ("#b45a26", "#f2e6d0", "#e89a96", True),    # red-brown, white patches
    ("#e6d6b4", "#7a4422", "#e6aaa2", False),   # cream, brown patches
    ("#2e262c", "#efe8de", "#d89494", True),    # black, white
    ("#c88438", "#4e2c14", "#e4a29a", False),   # tan brindle
    ("#8e3e20", "#d8b48a", "#e09c9a", True),    # dark red, sandy
    ("#d8c29a", "#b05a26", "#eaaca4", True),    # dun with red
    ("#6a4a36", "#e8dcc8", "#d8a09a", True),    # chocolate, cream
    ("#a8a098", "#3a3034", "#dca8a2", False),   # grey roan, dark
]


def lin(h):
    h = h.lstrip("#"); return tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4)) + (1.0,)


def ink_mat():
    """hull ink (probe 2026-11-28, probe/probe2.png): the hull is a linked duplicate pushed out along its normals; only
    its BACK faces draw, in flat ink, so it shows as an outline round the silhouette and nowhere else"""
    m = bpy.data.materials.get("ink_hull_dup")
    if m: return m
    m = bpy.data.materials.new("ink_hull_dup"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); mx = nt.nodes.new("ShaderNodeMixShader"); g = nt.nodes.new("ShaderNodeNewGeometry")
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = lin("#141018"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(g.outputs["Backfacing"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    return m


def principled(name, col, rough=0.8, coat=0.0, spec=0.3):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Specular IOR Level"].default_value = spec
    return m


def coat_mat(seed, c):
    """base coat mixed with patch colour (attr R), white socks (attr B); a soft clearcoat for the stretched belly sheen"""
    m = bpy.data.materials.new("coat_%d" % seed); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.72; b.inputs["Specular IOR Level"].default_value = 0.25
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "coat"
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(at.outputs["Color"], sp.inputs[0])
    def crisp(sock):   # painted edge: the soft vertex mask squeezed into a narrow band
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.42; mr.inputs["From Max"].default_value = 0.58
        nt.links.new(sock, mr.inputs["Value"]); return mr.outputs["Result"]
    m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.inputs["A"].default_value = lin(c[0]); m1.inputs["B"].default_value = lin(c[1])
    nt.links.new(crisp(sp.outputs[0]), m1.inputs["Factor"])
    m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.inputs["B"].default_value = lin("#f2ece2")
    nt.links.new(m1.outputs["Result"], m2.inputs["A"]); nt.links.new(crisp(sp.outputs[2]), m2.inputs["Factor"])
    # back-light streak (attr G): a pale painted stripe along the back, like his horse
    m3 = nt.nodes.new("ShaderNodeMix"); m3.data_type = "RGBA"; m3.inputs["B"].default_value = lin("#fff2dc")
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.4
    nt.links.new(sp.outputs[1], mul.inputs[0]); nt.links.new(mul.outputs[0], m3.inputs["Factor"])
    nt.links.new(m2.outputs["Result"], m3.inputs["A"]); nt.links.new(m3.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Coat Weight"].default_value = 0.12; b.inputs["Coat Roughness"].default_value = 0.35
    return m


def bone_world(arm, name, tail=False):
    b = arm.data.bones[name]; return arm.matrix_world @ (b.tail_local if tail else b.head_local)


def tube_mesh(name, pts, r0, r1, ring=10):
    """a tapered tube along world points; vertex attr 't' 0 root -> 1 tip"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); n = len(pts); rings = []
    up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = i / (n - 1); d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(up); a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0)); bb = d.cross(a).normalized()
        r = r0 + (r1 - r0) * t ** 0.9
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / ring) + bb * math.sin(2 * math.pi * k / ring)) * r) for k in range(ring)])
    for i in range(n - 1):
        for k in range(ring):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % ring], rings[i + 1][(k + 1) % ring], rings[i + 1][k]))
    tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * r1)
    for k in range(ring): bm.faces.new((rings[-1][k], rings[-1][(k + 1) % ring], tip))
    bm.faces.new(list(reversed(rings[0])))
    bm.normal_update(); bm.to_mesh(me); bm.free()
    at = me.attributes.new("t", "FLOAT", "POINT")
    for i in range(n):
        for k in range(ring): at.data[i * ring + k].value = i / (n - 1)
    at.data[n * ring].value = 1.0
    for p in me.polygons: p.use_smooth = True
    return me


def horn_mat():
    m = bpy.data.materials.get("longhorn")
    if m: return m
    m = bpy.data.materials.new("longhorn"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "t"
    cr = nt.nodes.new("ShaderNodeValToRGB"); e = cr.color_ramp
    e.elements[0].position = 0.0; e.elements[0].color = lin("#c8b07e"); e.elements[1].position = 0.78; e.elements[1].color = lin("#f4ead0")
    el = e.elements.new(0.93); el.color = lin("#3a2a20")
    nt.links.new(at.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.38; b.inputs["Coat Weight"].default_value = 0.3
    return m


def add_ink(obj, thick):
    """ink outline: a LINKED duplicate (same mesh, so shape keys and the rig follow) with the same modifier stack plus a
    Displace along the normals; its material slots are overridden with the back-face ink. thick is in WORLD metres."""
    bpy.context.view_layer.update(); ws = max(1e-6, sum(obj.matrix_world.to_scale()) / 3)
    d = obj.copy(); d.name = obj.name + "_ink"
    for cc in obj.users_collection: cc.objects.link(d)
    for sl in d.material_slots: sl.link = "OBJECT"; sl.material = ink_mat()
    md = d.modifiers.new("push", "DISPLACE"); md.strength = thick / ws; md.mid_level = 0.0; md.direction = "NORMAL"
    d.visible_shadow = False; d.visible_diffuse = False; d.visible_glossy = False; d.visible_transmission = False
    return d


def parent_bone(obj, arm, bone):
    mw = obj.matrix_world.copy(); obj.parent = arm; obj.parent_type = "BONE"; obj.parent_bone = bone
    bpy.context.view_layer.update(); obj.matrix_world = mw


_CACHE = {}


COW_SCALE = 0.95   # r3c (user 2026-11-29: "make the cows bigger... proportionally to a human"; r2 had 0.74)


def make_cow(seed=0, at=(0, 0, 0), yaw=0.0, action="Idle", frame=1, bloat=0.0, skinny=0.0, tail_up=0.0, head_scale=1.35, tongue=0.0, coll=None, scale=None, lick=False):
    if not lick: tongue = 0.0   # r4: licking cows keep a tongue (user 2026-11-30: "they got to lick the fence posts, lick the people")
    # r3b (user 2026-11-29: "why is their tongue out?"): no tongues
    r = random.Random(seed * 7919 + 13); c = COATS[seed % len(COATS)]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLB)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE"); body = next(o for o in new if o.type == "MESH" and o.name.startswith("Cow"))
    for o in new:
        if o.type == "MESH" and o is not body: bpy.data.objects.remove(o, do_unlink=True)
    top = arm
    while top.parent: top = top.parent
    # rest pose while building: the importer leaves an action playing at the current scene frame, and the eyes/horns are
    # parented to the posed Head bone - built on a posed head they float off it in every other pose (shots 16/17, p1)
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones: pb.matrix_basis.identity()
    bpy.context.view_layer.update()
    # --- scale to LENGTH along the body, find the axes at rest ---
    head = bone_world(arm, "Head", tail=True); rump = bone_world(arm, "Tail1")
    s = LENGTH / max(0.01, (head - rump).length) * 0.92
    top.scale = top.scale * s; bpy.context.view_layer.update()
    head = bone_world(arm, "Head", tail=True); rump = bone_world(arm, "Tail1")
    F = Vector((head.x - rump.x, head.y - rump.y, 0)).normalized(); Z = Vector((0, 0, 1)); S = F.cross(Z).normalized()
    mw = body.matrix_world; mwi3 = mw.to_3x3().inverted()
    me = body.data
    W = [mw @ v.co for v in me.vertices]
    minz = min(p.z for p in W); maxz = max(p.z for p in W)
    H = maxz - minz
    # --- drop the old tiny eyes and horns (replaced below), remember where they were ---
    mats = [m.name.split(".")[0] for m in me.materials]
    bm = bmesh.new(); bm.from_mesh(me)
    eye_pts = {1: [], -1: []}; horn_pts = {1: [], -1: []}; muz = []
    kill = []
    for f in bm.faces:
        nm = mats[f.material_index] if f.material_index < len(mats) else ""
        if nm == "Muzzle" and (mw @ f.calc_center_median() - head).length < 0.3 * LENGTH: muz.append(mw @ f.calc_center_median())   # not the udder (same pink)
        if nm in ("Eye_White", "Eye_Black", "Horns"):
            cw = mw @ f.calc_center_median(); side = 1 if (cw - head).dot(S) > 0 else -1
            (eye_pts if nm.startswith("Eye") else horn_pts)[side].append(cw); kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    # the glTF comes in flat-shaded with every face split off; weld it into one skin so smoothing and the hull work
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.to_mesh(me); bm.free()
    W = [mw @ v.co for v in me.vertices]
    # --- materials ---
    cm = coat_mat(seed, c)
    for i, nm in enumerate(mats):
        if nm in ("Main", "Main_Light"): me.materials[i] = cm
        elif nm == "Muzzle": me.materials[i] = principled("muzzle_%d" % seed, lin(c[2]), rough=0.45, coat=0.2)
        elif nm == "Hooves": me.materials[i] = principled("hoof_%d" % seed, lin("#2a1e1a"), rough=0.5)
    # --- coat attribute from REST positions: R patches, G back streak, B socks ---
    ca = me.color_attributes.new("coat", "FLOAT_COLOR", "POINT")
    off = Vector((r.uniform(0, 50), r.uniform(0, 50), r.uniform(0, 50)))
    spine_z = bone_world(arm, "Torso2").z
    for i, p in enumerate(W):
        q = p / LENGTH * 2.6 + off
        n1 = noise.noise(q) + 0.45 * noise.noise(q * 2.3)
        patch = min(1.0, max(0.0, (n1 - 0.12) * 5.0)) if c[1] else 0.0
        hz = (p.z - minz) / H
        sock = min(1.0, max(0.0, (0.2 - hz) * 14.0)) if c[3] else 0.0
        side = abs((p - rump).dot(S)) / (H * 0.3)
        streak = max(0.0, 1.0 - abs(p.z - (spine_z + 0.03 * H)) / (0.08 * H)) * max(0.0, 1 - side) * (1.0 if hz > 0.55 else 0.0)
        ca.data[i].color = (patch, streak, sock, 1.0)
    # --- shape keys ---
    if not me.shape_keys: body.shape_key_add(name="Basis")
    groups = {g.index: g.name for g in body.vertex_groups}
    torso = {"Body", "Back", "Torso", "Torso2", "Torso3"}
    sF, sB = bone_world(arm, "FrontShoulder.L").dot(F), bone_world(arm, "BackShoulder.L").dot(F)
    mid = (sF + sB) / 2; half = (sF - sB) / 2 * 1.15
    def spine_at(p):   # a point on the spine line at the same position along the body
        return rump + F * (p - rump).dot(F) + Z * (spine_z - rump.z)
    offs = []; TW = []; US = []; RAD = []
    for v, p in zip(me.vertices, W):
        wt = sum(g.weight for g in v.groups if groups.get(g.group) in torso)
        u = ((p.dot(F)) - mid) / half
        prof = max(0.0, 1 - u * u) ** 0.8
        below = min(1.0, max(0.0, (spine_z - p.z) / (0.25 * H) + 0.35))
        rad = p - spine_at(p); rad -= F * rad.dot(F)
        d = rad.normalized() if rad.length > 1e-5 else -Z
        offs.append((wt * prof * below, d)); TW.append(wt); US.append(u); RAD.append(rad)
    def key(name, amt, down):
        k = body.shape_key_add(name=name, from_mix=False)
        vecs = [(d * amt + Z * (-down)) * w for (w, d) in offs]
        for _ in range(3):   # relax so the swell has no kinks
            acc = [Vector() for _ in vecs]; cnt = [0] * len(vecs)
            for e in me.edges:
                a, b = e.vertices; acc[a] += vecs[b]; acc[b] += vecs[a]; cnt[a] += 1; cnt[b] += 1
            vecs = [(vecs[i] * 0.5 + acc[i] / cnt[i] * 0.5) if cnt[i] else vecs[i] for i in range(len(vecs))]
        for i, dv in enumerate(vecs): k.data[i].co = me.vertices[i].co + mwi3 @ dv
        return k
    kb = key("bloat", 0.4 * H, 0.13 * H)   # r2: bloat is a real cartoon barrel
    def gs(x, c, w): return math.exp(-((x - c) / w) ** 2)
    def skinny_key():
        """r3 (user): starving, not hollowed out. The chest keeps its depth; the whole body goes narrow, the belly tucks
        up behind the ribs, the flank sinks in front of the hips, and the bones show: a spine ridge, jutting hip bones,
        and a rib cage (geometry here + painted/bumped ribs on the coat below)."""
        k = body.shape_key_add(name="skinny", from_mix=False); vecs = []
        for p, tw, u, rad in zip(W, TW, US, RAD):
            if tw < 1e-3: vecs.append(Vector()); continue
            lat = rad.dot(S); vz = p.z - spine_z; sg = 1.0 if lat >= 0 else -1.0
            behind = min(1.0, max(0.0, (0.2 - u) / 0.5))                 # 0 on the rib cage, 1 behind it
            dv = -S * lat * (0.16 + 0.16 * behind)                         # narrow everywhere, more behind the ribs
            under = min(1.0, max(0.0, -vz / (0.3 * H) - 0.15))
            dv += Z * (0.15 * H * behind * under + 0.02 * H * (1 - behind) * under)   # belly tucked up, chest stays deep
            dv += -S * sg * 0.06 * H * gs(u, -0.5, 0.28) * gs(vz, -0.08 * H, 0.16 * H)  # hollow flank in front of the hips
            hip = gs(u, -0.92, 0.16) * gs(vz, -0.03 * H, 0.09 * H) * min(1.0, abs(lat) / (0.08 * H))
            dv += (S * sg * 0.06 * H + Z * 0.045 * H) * hip                # hook bones jut out at the top corners of the rump
            dv += Z * 0.045 * H * max(0.0, 1 - abs(lat) / (0.07 * H)) * min(1.0, max(0.0, vz / (0.04 * H) + 0.5))   # spine ridge
            rib = gs(u, 0.35, 0.45) * gs(vz, -0.14 * H, 0.16 * H) * min(1.0, abs(lat) / (0.1 * H))
            dv += -S * sg * 0.025 * H * rib                                # skin pulled in tight over the barrel of ribs
            vecs.append(dv * tw)
        acc = [Vector() for _ in vecs]; cnt = [0] * len(vecs)   # one light relax pass (keeps the bones)
        for e in me.edges:
            a_, b_ = e.vertices; acc[a_] += vecs[b_]; acc[b_] += vecs[a_]; cnt[a_] += 1; cnt[b_] += 1
        vecs = [(vecs[i] * 0.65 + acc[i] / cnt[i] * 0.35) if cnt[i] else vecs[i] for i in range(len(vecs))]
        for i, dv in enumerate(vecs): k.data[i].co = me.vertices[i].co + mwi3 @ dv
        return k
    ks = skinny_key()
    # skinny ribs. r3b (user 2026-11-29: the ribs ran past the chest onto the front leg muscles and read as grill marks /
    # zebra stripes): soft rounded ribs, masked in the SHADER to an oval over the rib cage (behind the shoulder, above the
    # belly), in object space so instanced herd cows keep it. The vertex attribute only carries the "is a flank" factor.
    if skinny > 0.01:
        rz = me.attributes.new("ribzone", "FLOAT", "POINT")
        for i, (p, (wv, dv)) in enumerate(zip(W, offs)):
            side_ = abs(dv.dot(S)); rz.data[i].value = min(1.0, max(0.0, (side_ - 0.12) / 0.25))
        M3 = mw.to_3x3(); spn = bone_world(arm, "Torso2")
        Cw = F * (mid + RIB_UC * half) + S * spn.dot(S) + Z * (spine_z - RIB_ZC * H)
        Co = mw.inverted() @ Cw
        GF = (M3.transposed() @ F) / (RIB_UR * half); GZ = (M3.transposed() @ Z) / (RIB_ZR * H)
        GR = M3.transposed() @ (F - Z * 0.4).normalized()          # world distance along the rib slant
        nt_ = cm.node_tree; N_ = nt_.nodes; L_ = nt_.links.new; bsdf = N_["Principled BSDF"]
        src = bsdf.inputs["Base Color"].links[0].from_socket
        def vm(op, a, b=None):
            n_ = N_.new("ShaderNodeVectorMath"); n_.operation = op; L_(a, n_.inputs[0])
            if isinstance(b, (tuple, Vector)): n_.inputs[1].default_value = tuple(b)
            elif b is not None: L_(b, n_.inputs[1])
            return n_.outputs["Value"] if op == "DOT_PRODUCT" else n_.outputs["Vector"]
        def mth(op, a, b=None):
            n_ = N_.new("ShaderNodeMath"); n_.operation = op
            for k_, x in enumerate((a, b)):
                if x is None: continue
                if isinstance(x, (int, float)): n_.inputs[k_].default_value = x
                else: L_(x, n_.inputs[k_])
            return n_.outputs[0]
        tc_ = N_.new("ShaderNodeTexCoord"); d_ = vm("SUBTRACT", tc_.outputs["Object"], Co)
        a_ = vm("DOT_PRODUCT", d_, GF); b_ = vm("DOT_PRODUCT", d_, GZ)
        e_ = mth("ADD", mth("MULTIPLY", a_, a_), mth("MULTIPLY", b_, b_))
        ov = N_.new("ShaderNodeMapRange"); ov.interpolation_type = "SMOOTHSTEP"; ov.clamp = True
        ov.inputs["From Min"].default_value = 1.0; ov.inputs["From Max"].default_value = 0.4; L_(e_, ov.inputs["Value"])
        za = N_.new("ShaderNodeAttribute"); za.attribute_name = "ribzone"
        mask = mth("MULTIPLY", ov.outputs["Result"], za.outputs["Fac"])
        ph = mth("MULTIPLY", vm("DOT_PRODUCT", tc_.outputs["Object"], GR), 2 * math.pi / (RIB_SP * LENGTH))
        sn = mth("SINE", ph)
        groove = N_.new("ShaderNodeMapRange"); groove.interpolation_type = "SMOOTHSTEP"; groove.clamp = True   # dark gaps between the ribs
        groove.inputs["From Min"].default_value = 0.1; groove.inputs["From Max"].default_value = -0.85; L_(sn, groove.inputs["Value"])
        gm_ = mth("MULTIPLY", mth("MULTIPLY", groove.outputs["Result"], mask), 0.8 * min(1.0, skinny))
        mx = N_.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; L_(gm_, mx.inputs["Factor"]); L_(src, mx.inputs["A"])
        [x for x in mx.inputs if x.identifier == "B_Color"][0].default_value = (0.45, 0.32, 0.26, 1)
        L_(mx.outputs["Result"], bsdf.inputs["Base Color"])
        ht = mth("MULTIPLY", mth("MULTIPLY", mth("ADD", sn, 1.0), 0.5), mask)              # each rib a rounded ridge
        bp = N_.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8 * min(1.0, skinny); bp.inputs["Distance"].default_value = 0.025
        L_(ht, bp.inputs["Height"]); L_(bp.outputs["Normal"], bsdf.inputs["Normal"])
        if os.environ.get("COW_RIBDBG"): print("RIBDBG C", tuple(round(v, 3) for v in Cw), "half %.3f H %.3f" % (half, H))
    kb.value = bloat; ks.value = skinny * (1 - bloat)
    # --- smooth + ink ---
    for p in me.polygons: p.use_smooth = True
    sd = body.modifiers.new("smooth", "SUBSURF"); sd.levels = 1; sd.render_levels = 2
    add_ink(body, 0.03 * LENGTH / 2.5)
    # --- face parts on the Head bone: eyes set into the front of the face with a calm upper lid, a cartoon tongue out of a
    # dark open mouth, short horns growing up out of the skull. All bone-parented, so they move with every head action. ---
    hb = arm.data.bones["Head"]; hc = (bone_world(arm, "Head") + bone_world(arm, "Head", True)) / 2
    def ell(name, center, radius, nrm, flat, mat, keep=None, seg=40, ring=20, squash=(1.0, 1.0)):
        """an ellipsoid built straight in world space: local Z = nrm (flattened by 'flat'); keep(p_local_unit) drops verts"""
        q = Vector((0, 0, 1)).rotation_difference(nrm); me_ = bpy.data.meshes.new(name); bm_ = bmesh.new()
        bmesh.ops.create_uvsphere(bm_, u_segments=seg, v_segments=ring, radius=1.0)
        if keep: bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if not keep(v.co.copy())], context="VERTS")
        for v in bm_.verts:
            p = v.co; v.co = center + q @ Vector((p.x * radius * squash[0], p.y * radius * squash[1], p.z * radius * flat))
        bm_.to_mesh(me_); bm_.free()
        for p in me_.polygons: p.use_smooth = True
        o = bpy.data.objects.new(name, me_); bpy.context.scene.collection.objects.link(o); o.data.materials.append(mat); return o, q
    lid_m = principled("lid_%d" % seed, lin(c[0]), rough=0.7)
    white_m = principled("eyewhite", lin("#fbf8f0"), rough=0.3, coat=0.4)
    iris_m = principled("iris", lin("#24140c"), rough=0.1, coat=1.0)
    glint_m = bpy.data.materials.get("glint") or principled("glint", lin("#ffffff"), rough=0.2)
    if not glint_m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value:
        bb_ = glint_m.node_tree.nodes["Principled BSDF"]; bb_.inputs["Emission Color"].default_value = (1, 1, 1, 1); bb_.inputs["Emission Strength"].default_value = 1.5
    for side in (1, -1):
        e0 = sum(eye_pts[side], Vector()) / len(eye_pts[side]) if eye_pts[side] else hc + S * side * 0.12
        nrm = (e0 - hc); nrm -= Z * nrm.dot(Z) * 0.5; nrm = (nrm.normalized() * 0.55 + F * 0.7 + Z * 0.12).normalized()
        e0 = e0 + F * 0.03 * LENGTH + Z * 0.008 * LENGTH - S * side * abs((e0 - hc).dot(S)) * 0.12
        er = 0.07 * LENGTH / 2.5; ec = e0.lerp(hc, 0.06) - nrm * er * 0.42
        upw = (Z - nrm * Z.dot(nrm)).normalized()
        eye, q = ell("cow%d_eye%d" % (seed, side), ec, er, nrm, 0.62, white_m, squash=(1.12, 0.95))
        up_l = q.inverted() @ upw
        iris, _ = ell("cow%d_iris%d" % (seed, side), ec + nrm * er * 0.3 + F * er * 0.14, er * 0.78, nrm, 0.5, iris_m, squash=(1.0, 1.05))
        gl_, _ = ell("cow%d_glint%d" % (seed, side), ec + nrm * er * 0.7 + upw * er * 0.28 + F * er * 0.2, er * 0.15, nrm, 0.5, glint_m, seg=16, ring=8)
        # the upper lid: a coat-coloured cap over the top third of the eye (calm, a little sleepy)
        lid, _ = ell("cow%d_lid%d" % (seed, side), ec, er * 1.1, nrm, 0.7, lid_m, keep=lambda p: p.dot(up_l) > 0.28, squash=(1.14, 1.0))
        for o in (eye, iris, gl_, lid): parent_bone(o, arm, "Head")
        gl_.visible_shadow = False
        add_ink(eye, 0.006 * LENGTH / 2.5); add_ink(lid, 0.006 * LENGTH / 2.5)
    # --- tongue (licking / drinking): a broad wet cartoon tongue with a centre groove, hanging out of a dark open mouth ---
    if tongue > 0 and muz:
        mfront = max(muz, key=lambda p: p.dot(F)); mlow = min(muz, key=lambda p: p.z)
        mouth = Vector((mfront.x, mfront.y, mlow.z)) - F * 0.035 * LENGTH + Z * 0.03 * LENGTH
        mth, _ = ell("cow%d_mouth" % seed, mouth, 0.05 * LENGTH / 2.5 * 1.6, (F * 0.7 - Z * 0.7).normalized(), 0.35, principled("mouth", lin("#3a1216"), rough=0.6), squash=(1.0, 1.25))
        parent_bone(mth, arm, "Head")
        Lt = 0.11 * LENGTH * tongue; Wt = 0.028 * LENGTH; Tt = 0.019 * LENGTH   # r4 t8 (user: 'not like pink trowels'): narrow, rounded, thick
        D = (F * 0.25 - Z * 0.97).normalized(); Nn = S.cross(D).normalized()
        if Nn.dot(F) < 0: Nn = -Nn
        base = mouth - D * Lt * 0.18
        me_ = bpy.data.meshes.new("tongue"); bm_ = bmesh.new(); bmesh.ops.create_uvsphere(bm_, u_segments=40, v_segments=20, radius=1.0)
        for v in bm_.verts:
            p = v.co.copy(); s_ = min(1.0, max(0.0, (p.x + 1) / 2))
            w_ = Wt * (0.72 + 0.32 * math.sin(min(1.0, s_ * 1.1) * math.pi * 0.62)); t_ = Tt * (1.0 - 0.35 * s_)
            z_ = p.z * t_
            if p.z > 0: z_ -= Tt * 0.55 * math.exp(-(p.y / 0.22) ** 2) * p.z * (0.3 + 0.7 * s_)   # the centre groove
            v.co = base + D * (s_ * Lt) + Nn * (0.22 * Lt * s_ ** 2.2) + S * (p.y * w_) + Nn * z_   # tip curls up a little
        bm_.to_mesh(me_); bm_.free()
        for p in me_.polygons: p.use_smooth = True
        tg = bpy.data.objects.new("cow%d_tongue" % seed, me_); bpy.context.scene.collection.objects.link(tg)
        tg.data.materials.append(principled("tongue", lin("#b8586e"), rough=0.38, coat=0.45))   # a real cow tongue: dusky pink, wet, not candy
        parent_bone(tg, arm, "Head"); add_ink(tg, 0.006 * LENGTH / 2.5)
        if lick:   # r4 t8: tongue in, mouth shut until a lick is keyed (R4.lick unhides them only while licking)
            tg.hide_render = True; mth.hide_render = True
            for ch in tg.children: ch.hide_render = True
    # --- horns: short and stout, rooted deep in the skull, growing UP out of the top of the head and curving in ---
    Lh = r.uniform(0.1, 0.115) * LENGTH
    for side in (1, -1):
        h0 = sum(horn_pts[side], Vector()) / len(horn_pts[side]) if horn_pts[side] else hc + Z * 0.12 + S * side * 0.08
        h0 = h0.lerp(hc, 0.45)
        pts = []
        for k in range(16):
            t = k / 15
            pts.append(h0 + S * side * Lh * (1.35 * t - 0.55 * t * t) + Z * Lh * (0.1 * t + 0.62 * t ** 2.2) + F * Lh * 0.15 * math.sin(math.pi * t))
        ho = bpy.data.objects.new("cow%d_horn%d" % (seed, side), tube_mesh("horn", pts, 0.085 * LENGTH / 2.5, 0.01, ring=16))
        bpy.context.scene.collection.objects.link(ho); ho.data.materials.append(horn_mat())
        parent_bone(ho, arm, "Head")
        add_ink(ho, 0.01 * LENGTH / 2.5)
    # --- cartoon head + tail lift: Transform constraints off a fixed control empty, so they sit on top of any action ---
    ctl = bpy.data.objects.new("cow%d_ctl" % seed, None); bpy.context.scene.collection.objects.link(ctl)
    def tcon(pb, name, scale=None, rot_x=None, infl=1.0):
        con = pb.constraints.new("TRANSFORM"); con.name = name; con.target = ctl; con.influence = infl
        con.target_space = "LOCAL"; con.owner_space = "LOCAL"
        con.from_max_x = con.from_max_y = con.from_max_z = 1.0   # a real source range: control at 0 -> the 'to_min' values
        if scale is not None:
            con.map_to = "SCALE"; con.mix_mode_scale = "MULTIPLY"
            con.to_min_x_scale = con.to_min_y_scale = con.to_min_z_scale = scale
            con.to_max_x_scale = con.to_max_y_scale = con.to_max_z_scale = scale
        else:
            con.map_to = "ROTATION"; con.mix_mode_rot = "AFTER"; con.to_min_x_rot = con.to_max_x_rot = rot_x
        return con
    tcon(arm.pose.bones["Head"], "big_head", scale=head_scale)
    for i in range(1, 8):
        tb = arm.pose.bones.get("Tail%d" % i)
        if tb: tcon(tb, "tail_up", rot_x=math.radians(38 if i < 3 else 9), infl=tail_up)
    arm["ctl"] = ctl.name
    # --- pose: action at a frame, tail lift on top ---
    act = (bpy.data.actions.get(action) or bpy.data.actions.get("AnimalArmature|" + action)) if action else None
    arm.animation_data_create(); arm.animation_data.action = act
    if getattr(arm.animation_data, "action_slot", None) is None and act is not None and len(getattr(act, "slots", [])):
        arm.animation_data.action_slot = act.slots[0]
    arm["cow_frame"] = frame
    # --- place ---
    top.location = Vector(at); top.rotation_mode = "XYZ"
    sc_ = COW_SCALE if scale is None else scale; top.scale = tuple(c * sc_ for c in top.scale)
    yaw0 = math.atan2(F.y, F.x)
    top.rotation_euler.z += yaw - yaw0
    keep = [o for o in bpy.data.objects if o not in before]
    if coll:
        for o in keep:
            for cc in list(o.users_collection): cc.objects.unlink(o)
            coll.objects.link(o)
    return arm


# ------------------------------------------------------------------ test lineup
def _test(out, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
        for d in pr.devices: d.use = True
    except Exception: pass
    sc.cycles.samples = samples; sc.cycles.seed = 0; sc.cycles.use_animated_seed = False; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(ROOT, "assets", "dl_hdri", "qwantani_mid_morning_puresky_2k.hdr"))
    nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 0.6
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = 4.0; sun.data.angle = math.radians(2); sun.rotation_euler = (math.radians(50), 0, math.radians(-35)); sun.data.color = lin("#fff0d8")[:3]
    bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.active_object
    gm = bpy.data.materials.new("ground"); gm.use_nodes = True; gb = gm.node_tree.nodes["Principled BSDF"]; gb.inputs["Base Color"].default_value = lin("#b89a6a"); gb.inputs["Roughness"].default_value = 0.95
    g.data.materials.append(gm)
    close = os.environ.get("COW_CLOSE") == "1"
    cows = [dict(seed=0, at=(-4.2, 0.6, 0), yaw=math.radians(-20), action="Walk", frame=8),
            dict(seed=1, at=(-1.3, -0.4, 0), yaw=math.radians(-60), action="Idle", frame=20, bloat=1.0),
            dict(seed=2, at=(1.4, 0.4, 0), yaw=math.radians(-100), action="Idle_Headlow", frame=40, tongue=1.0),
            dict(seed=3, at=(4.2, -0.2, 0), yaw=math.radians(160), action="Idle", frame=10, bloat=1.0, tail_up=1.0),
            dict(seed=4, at=(-2.8, 3.6, 0), yaw=math.radians(-150), action="Eating", frame=30, skinny=1.0),
            dict(seed=5, at=(2.6, 3.8, 0), yaw=math.radians(-30), action="Gallop", frame=5)]
    if os.environ.get("COW_SKINNY") == "1":   # r3: the starving look from side, 3/4 front, 3/4 back, with a normal cow
        cows = [dict(seed=7, at=(-4.4, 0, 0), yaw=0.0, action="Idle_Headlow", frame=40, skinny=1.0),
                dict(seed=4, at=(-1.4, 0.3, 0), yaw=math.radians(-45), action="Idle", frame=20, skinny=1.0),
                dict(seed=2, at=(1.6, 0.3, 0), yaw=math.radians(-140), action="Eating", frame=30, skinny=1.0),
                dict(seed=0, at=(4.5, 0, 0), yaw=0.0, action="Idle", frame=10)]
        close = True
    if os.environ.get("COW_TURN") == "1":   # rest-pose turnaround: side, front, back, 3/4
        cows = [dict(seed=3, at=(-4.5 + 3.0 * k, 0, 0), yaw=y, action=None, frame=1, bloat=1.0, tail_up=1.0, tongue=0.6)
                for k, y in enumerate((0.0, -math.pi / 2, math.pi / 2, -math.pi / 4))]
        close = True
    if os.environ.get("COW_HEAD") == "1":   # one cow alone, front 3/4, for the face
        cows = [dict(seed=6, at=(0, 0, 0), yaw=math.radians(-50), action="Idle", frame=10, tongue=1.0),
                dict(seed=2, at=(-3.5, 3.0, 0), yaw=math.radians(-80), action="Idle_Headlow", frame=40)]
    elif close and os.environ.get("COW_SKINNY") != "1":   # side-on detail check: tail lift, tongue, head size
        cows = [dict(seed=6, at=(-2.9, 0, 0), yaw=0.0, action="Idle", frame=10, tongue=1.0),
                dict(seed=3, at=(0.0, 0, 0), yaw=math.pi, action="Idle", frame=10, bloat=1.0, tail_up=1.0),
                dict(seed=7, at=(2.9, 0, 0), yaw=0.0, action="Idle_Headlow", frame=40, skinny=1.0)]
    arms = [make_cow(**c) for c in cows]
    for a, c in zip(arms, cows):
        sc.frame_set(c["frame"])
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 35; cam.location = (0.3, -11.5, 2.4) if not close else (0.0, -10.5, 1.5)
    d = (Vector((0, 1.0, 1.0)) if not close else Vector((0, 0, 0.95))) - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 11.5 if not close else 10.5; cam.data.dof.aperture_fstop = 5.6
    # the lineup cows use different frames: bake each one's pose by evaluating its action at its own frame
    for a, c in zip(arms, cows):
        act = a.animation_data.action
        if act is None: continue
        a.animation_data.action_extrapolation = "HOLD"
        st = a.animation_data.nla_tracks.new(); stp = st.strips.new("p", 1, act); a.animation_data.action = None
        stp.action_frame_start = stp.action_frame_end = c["frame"]; stp.frame_end = 400
    sc.frame_set(1)
    if os.environ.get("COW_HEAD") == "1":   # 3/4 head close-up of the left cow: horns, eyes, tongue
        hb = arms[0].matrix_world @ arms[0].pose.bones["Head"].tail
        cam.location = hb + Vector((0.5, -2.7, 0.3)); d = hb - cam.location; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 50; cam.data.dof.focus_distance = d.length; cam.data.dof.aperture_fstop = 8
    if os.environ.get("COW_NOINK") == "1":
        for o in bpy.data.objects:
            for md in o.modifiers:
                if md.type == "SOLIDIFY": md.show_render = False
    if os.environ.get("COW_SMALL") == "1": sc.render.resolution_percentage = 50
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
    print("TEST wrote", out)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--test" in a:
        smp = int(a[a.index("--samples") + 1]) if "--samples" in a else 96
        _test(os.path.abspath(a[a.index("--test") + 1]), smp)
