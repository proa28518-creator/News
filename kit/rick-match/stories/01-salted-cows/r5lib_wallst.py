"""r5 wallst: set additions for the Wall Street section (anim_r5_wallst.py). New file; sets.py is used, never edited.
Layout (hall 34 x 22, post at (0, 5.2), right pit (10, 6.4)):
  the pedestal PED (6.5, -3.5), top 1.5 m          - HE sells from it, the traders crowd round
  the COW & CO. board on the right wall (x 17), y -4.2..1.2, z 2.4..7.8, in a glass tank that fills with water
  the EXIT door in the right wall at y = DOOR_Y    - the desks in front of it are cleared away"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Quaternion
import sets as S
import props_lib as P

HERE = os.path.dirname(os.path.abspath(__file__)); TEXW = os.path.join(HERE, "tex", "r5_wallst")
PED = Vector((6.5, -3.5, 0.0)); PED_R = 0.95; PED_H = 1.5
WALL_X = 17.0                       # inner face of the right wall
BOARD_C = Vector((WALL_X - 0.07, -1.5, 5.1)); BOARD_W, BOARD_H = 5.4, 4.5
TANK_D = 0.75                       # tank depth (glass front at WALL_X - TANK_D)
DOOR_Y = -5.9; DOOR_W, DOOR_H = 1.3, 2.45
CLEAR = (13.0, 17.5, -7.25, -4.45)    # desks removed in front of the door (x0, x1, y0, y1)


def _del_verts_in(o, x0, x1, y0, y1):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); mw = o.matrix_world
    kill = [v for v in bm.verts if x0 <= (mw @ v.co).x <= x1 and y0 <= (mw @ v.co).y <= y1]
    if kill: bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(me); bm.free(); return len(kill)


def clean_exchange():
    """remove the r3 gag props (share stack, watering can, placard), the frozen air papers, and the desks at the door"""
    n = 0
    for o in list(bpy.data.objects):
        nm = o.name
        kill = nm.startswith(("shares", "cert", "watering_can", "placard", "stack_table", "flyer"))
        if nm.startswith("paper") and o.type == "EMPTY" and o.location.z > 0.2: kill = True
        if o.type == "EMPTY" and nm.startswith("paper") and CLEAR[0] <= o.location.x <= CLEAR[1] and CLEAR[2] <= o.location.y <= CLEAR[3]: kill = True
        if nm.startswith("crt") and o.type == "MESH" and CLEAR[0] <= o.matrix_world.translation.x <= CLEAR[1] and CLEAR[2] <= o.matrix_world.translation.y <= CLEAR[3]: kill = True
        if o.type == "EMPTY" and nm.startswith("paper") and (Vector((o.location.x, o.location.y, 0)) - PED).length < PED_R + 0.1: kill = True
        if kill:
            for c in list(o.children_recursive): bpy.data.objects.remove(c, do_unlink=True)
            bpy.data.objects.remove(o, do_unlink=True); n += 1
    for nm in ("chairs", "paper_piles", "mugs", "crt_cases", "keyboards", "phones", "phone_cords"):
        o = bpy.data.objects.get(nm)
        if o and o.type == "MESH": n += _del_verts_in(o, *CLEAR)
    # the desk counters are long boxes (their verts sit at the row ends): cut the doorway gap out with a boolean
    cut = bpy.data.objects.new("desk_cutter", bpy.data.meshes.new("desk_cutter")); bpy.context.scene.collection.objects.link(cut)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(cut.data); bm.free()
    cut.location = ((CLEAR[0] + CLEAR[1]) / 2, (CLEAR[2] + CLEAR[3]) / 2, 1.0); cut.scale = (CLEAR[1] - CLEAR[0], CLEAR[3] - CLEAR[2], 4.0)
    for nm in ("desk_tops", "desk_bodies"):
        o = bpy.data.objects.get(nm)
        if not o: continue
        m = o.modifiers.new("gap", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = cut; m.solver = "EXACT"
        bpy.context.view_layer.objects.active = o
        try: bpy.ops.object.modifier_apply(modifier=m.name); n += 1
        except Exception as e: print("desk boolean", nm, e)
    bpy.data.objects.remove(cut, do_unlink=True)
    for o in list(bpy.data.objects):   # the post's paper tape and floor clutter right under the board tank
        if o.name.startswith("tape") and o.type == "MESH":
            pass
    return n


def pedestal():
    """a fluted marble pedestal with brass bands, a three-step base, the top slab HE stands on"""
    mar = S.flat_mat("ped_marble", "#e8dcc6", 0.28, coat=0.5); br = S.flat_mat("ped_brass", "#c89a40", 0.25, metal=1.0)
    dk = S.flat_mat("ped_vein", "#b8a88e", 0.35, coat=0.4)
    mb = P.MB(); bb = P.MB(); fl = P.MB(); T = Matrix.Translation(PED)
    P.lathe(mb, [(0, 0), (PED_R + 0.32, 0), (PED_R + 0.32, 0.12), (PED_R + 0.18, 0.12), (PED_R + 0.18, 0.24), (PED_R + 0.06, 0.24), (PED_R + 0.06, 0.36),
                 (PED_R - 0.12, 0.36), (PED_R - 0.18, 0.5), (PED_R - 0.18, PED_H - 0.2), (PED_R - 0.05, PED_H - 0.12), (PED_R + 0.08, PED_H - 0.1),
                 (PED_R + 0.08, PED_H), (0, PED_H)], 64, M=T)
    P.lathe(bb, [(PED_R - 0.17, 0.56), (PED_R - 0.13, 0.56), (PED_R - 0.13, 0.62), (PED_R - 0.17, 0.62)], 64, M=T)
    P.lathe(bb, [(PED_R - 0.17, PED_H - 0.3), (PED_R - 0.13, PED_H - 0.3), (PED_R - 0.13, PED_H - 0.24), (PED_R - 0.17, PED_H - 0.24)], 64, M=T)
    for k in range(20):   # flutes
        a = 2 * math.pi * k / 20; r_ = PED_R - 0.17
        P.box(fl, (0, 0, 0), (0.03, 0.06, PED_H - 1.0), M=Matrix.Translation(PED + Vector((r_ * math.cos(a), r_ * math.sin(a), 0.62 + (PED_H - 0.92) / 2))) @ Matrix.Rotation(a, 4, "Z"))
    mb.build("pedestal", [mar], None, sharp=30); bb.build("pedestal_brass", [br], None, sharp=30); fl.build("pedestal_flutes", [dk], None, sharp=30)


def door_set():
    """cut the doorway through the right wall's wainscot, a moulded wood casing, the EXIT sign, the bright street beyond"""
    cut = bpy.data.objects.new("door_cutter", bpy.data.meshes.new("door_cutter")); bpy.context.scene.collection.objects.link(cut)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(cut.data); bm.free()
    cut.location = (WALL_X + 0.3, DOOR_Y, DOOR_H / 2 - 0.05); cut.scale = (1.6, DOOR_W, DOOR_H + 0.1)
    for nm in ("wainscot", "upper_walls"):
        o = bpy.data.objects.get(nm)
        if not o: continue
        m = o.modifiers.new("door_hole", "BOOLEAN"); m.operation = "DIFFERENCE"; m.object = cut; m.solver = "EXACT"
        bpy.context.view_layer.objects.active = o
        try: bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception as e: print("door boolean", nm, e)
    bpy.data.objects.remove(cut, do_unlink=True)
    wood = S.flat_mat("door_casing", "#4a2c18", 0.45, coat=0.3)
    cb = P.MB(); x = WALL_X - 0.04
    P.box(cb, (x, DOOR_Y - DOOR_W / 2 - 0.09, DOOR_H / 2), (0.1, 0.18, DOOR_H + 0.05), bevel=0.02)
    P.box(cb, (x, DOOR_Y + DOOR_W / 2 + 0.09, DOOR_H / 2), (0.1, 0.18, DOOR_H + 0.05), bevel=0.02)
    P.box(cb, (x, DOOR_Y, DOOR_H + 0.11), (0.12, DOOR_W + 0.5, 0.22), bevel=0.02)
    P.box(cb, (WALL_X + 0.3, DOOR_Y, 0.01), (0.62, DOOR_W, 0.02))   # threshold
    cb.build("door_casing", [wood], None, sharp=30)
    S.plane("exit_sign", 0.8, 0.29, S.image_mat("exit_sign", os.path.join(TEXW, "exit_sign.png"), 0.4, emit=3.0), (WALL_X - 0.06, DOOR_Y, DOOR_H + 0.5), (0, 0, -math.pi / 2))
    st = S.plane("street_out", 5.0, 6.25, S.image_mat("street_out", os.path.join(TEXW, "street.png"), 0.9, emit=2.2), (WALL_X + 3.0, DOOR_Y, 2.4), (0, 0, -math.pi / 2))
    st.visible_shadow = False
    pv = P.MB(); P.box(pv, (WALL_X + 1.6, DOOR_Y, -0.03), (3.2, 7.0, 0.06)); pv.build("pavement_out", [S.flat_mat("pavement", "#cfc6b8", 0.8)], None)
    ld = bpy.data.lights.new("door_day", "AREA"); ld.shape = "RECTANGLE"; ld.size = DOOR_W; ld.size_y = DOOR_H; ld.energy = 140; ld.color = S.lin("#fff2d8")[:3]
    o = S.link(bpy.data.objects.new("door_day", ld)); o.location = (WALL_X + 0.45, DOOR_Y, DOOR_H / 2); o.rotation_euler = (0, -math.pi / 2, 0)


def build_set(cam):
    W = S.build_exchange(cam=cam)
    n = clean_exchange(); print("wallst: cleaned", n, flush=True)
    pedestal(); door_set()
    return W


# ================================================================ animated pieces (built after the set cache loads)
def board(reveal_f, price_f):
    """the COW & CO. board: base + crash line drawn up to `reveal` (u) + the price strip switching up -> down.
    reveal_f(f) and price_f(f) are keyed onto two value nodes. Returns the board object."""
    m = bpy.data.materials.new("cowco_board"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    uv = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs["UV"], sep.inputs[0])
    def img(png, ext="EXTEND"):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(TEXW, png), check_existing=True); t.extension = ext; t.interpolation = "Cubic"; return t
    tb = img("board_base.png"); L(uv.outputs["UV"], tb.inputs[0])
    tl = img("board_line.png", "CLIP"); L(uv.outputs["UV"], tl.inputs[0])
    rv = N.new("ShaderNodeValue"); rv.name = "reveal"; rv.label = "reveal"
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; L(sep.outputs["X"], lt.inputs[0]); L(rv.outputs[0], lt.inputs[1])
    la = N.new("ShaderNodeMath"); la.operation = "MULTIPLY"; L(lt.outputs[0], la.inputs[0]); L(tl.outputs["Alpha"], la.inputs[1])
    c1 = N.new("ShaderNodeMix"); c1.data_type = "RGBA"; L(la.outputs[0], c1.inputs[0]); L(tb.outputs["Color"], c1.inputs[6]); L(tl.outputs["Color"], c1.inputs[7])
    # the price strip: bottom 20% of the board
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 5.0, 1.0); L(uv.outputs["UV"], mp.inputs["Vector"])
    pu = img("price_up.png"); pd = img("price_down.png"); L(mp.outputs[0], pu.inputs[0]); L(mp.outputs[0], pd.inputs[0])
    pv = N.new("ShaderNodeValue"); pv.name = "price"; pv.label = "price"
    pm = N.new("ShaderNodeMix"); pm.data_type = "RGBA"; L(pv.outputs[0], pm.inputs[0]); L(pu.outputs["Color"], pm.inputs[6]); L(pd.outputs["Color"], pm.inputs[7])
    inb = N.new("ShaderNodeMath"); inb.operation = "LESS_THAN"; inb.inputs[1].default_value = 0.2; L(sep.outputs["Y"], inb.inputs[0])
    c2 = N.new("ShaderNodeMix"); c2.data_type = "RGBA"; L(inb.outputs[0], c2.inputs[0]); L(c1.outputs[2], c2.inputs[6]); L(pm.outputs[2], c2.inputs[7])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 2.4; L(c2.outputs[2], em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial"); L(em.outputs[0], out.inputs["Surface"])
    o = S.plane("cowco_board", BOARD_W, BOARD_H, m, tuple(BOARD_C), (0, 0, -math.pi / 2)); o.visible_shadow = False
    return o, rv, pv


def tank():
    """the glass tank in front of the board: a brass frame, a glass front, the black box behind"""
    br = S.flat_mat("tank_brass", "#c89a40", 0.28, metal=1.0); dk = S.flat_mat("tank_box", "#1c1a1e", 0.5)
    fr = P.MB(); bx = P.MB(); x0 = WALL_X - TANK_D; y0 = BOARD_C.y - BOARD_W / 2 - 0.08; y1 = BOARD_C.y + BOARD_W / 2 + 0.08
    z0 = BOARD_C.z - BOARD_H / 2 - 0.08; z1 = BOARD_C.z + BOARD_H / 2 + 0.08; t = 0.12
    for (yy, zz, sy, sz) in ((y0, (z0 + z1) / 2, t, z1 - z0 + t), (y1, (z0 + z1) / 2, t, z1 - z0 + t), ((y0 + y1) / 2, z0, y1 - y0 + t, t), ((y0 + y1) / 2, z1, y1 - y0 + t, t)):
        P.box(fr, (x0, yy, zz), (t, sy, sz), bevel=0.02)
        P.box(bx, ((x0 + WALL_X) / 2, yy, zz), (WALL_X - x0, sy * (0.6 if sy < 1 else 1.0), sz * (0.6 if sz < 1 else 1.0)))
    for k in range(1, 4):   # rivets/bolts along the frame
        pass
    fr.build("tank_frame", [br], None, sharp=30); bx.build("tank_box", [dk], None, sharp=30)
    gm = bpy.data.materials.new("tank_glass"); gm.use_nodes = True; nt = gm.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    tr = N.new("ShaderNodeBsdfTransparent"); gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.04
    fw = N.new("ShaderNodeLayerWeight"); fw.inputs["Blend"].default_value = 0.25
    mx = N.new("ShaderNodeMixShader"); L(fw.outputs["Fresnel"], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], out.inputs["Surface"])
    g = S.plane("tank_glass", y1 - y0, z1 - z0, gm, (x0 - 0.01, (y0 + y1) / 2, (z0 + z1) / 2), (0, 0, -math.pi / 2)); g.visible_shadow = False
    return dict(x0=x0, y0=y0 + t / 2, y1=y1 - t / 2, z0=z0 + t / 2, z1=z1 - t / 2)


def water_mat():
    """clear blue water: mostly see-through (the chart reads through it), a blue glow, a little gloss"""
    m = bpy.data.materials.get("tank_water")
    if m: return m
    m = bpy.data.materials.new("tank_water"); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = S.lin("#62b6ff")
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    # moving caustic ripples: a 4D noise whose W runs with the frame, ramped into two blues (real motion, no flashing)
    tc = N.new("ShaderNodeTexCoord"); nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 4.2
    nz.inputs["Detail"].default_value = 3.0; L(tc.outputs["Object"], nz.inputs["Vector"])
    fc = nz.inputs["W"].driver_add("default_value"); fc.driver.type = "SCRIPTED"; fc.driver.expression = "frame * 0.035"
    rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.44; rp.color_ramp.elements[0].color = S.lin("#1a5ec4")
    rp.color_ramp.elements[1].position = 0.60; rp.color_ramp.elements[1].color = S.lin("#3f9cf0"); L(nz.outputs["Fac"], rp.inputs[0]); L(rp.outputs[0], em.inputs["Color"])
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.12; gl.inputs["Color"].default_value = (0.35, 0.42, 0.5, 1)
    a1 = N.new("ShaderNodeAddShader"); L(em.outputs[0], a1.inputs[0]); L(gl.outputs[0], a1.inputs[1])
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.32; L(tr.outputs[0], mx.inputs[1]); L(a1.outputs[0], mx.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L(mx.outputs[0], out.inputs["Surface"]); return m


def foam_mat():
    return S.flat_mat("tank_foam", "#e8f6ff", 0.4, emit=0.6)


class Water:
    """the water in the tank: a box whose top is a wavy, sloshing grid (rebuilt per frame); a foam line on top"""
    def __init__(self, T, nx=40, ny=1):
        self.T = T; self.nx = nx
        self.o = bpy.data.objects.new("tank_water", bpy.data.meshes.new("tank_water")); bpy.context.scene.collection.objects.link(self.o)
        self.o.data.materials.append(water_mat()); self.o.visible_shadow = False
        self.foam = bpy.data.objects.new("tank_foam", bpy.data.meshes.new("tank_foam")); bpy.context.scene.collection.objects.link(self.foam)
        self.foam.data.materials.append(foam_mat()); self.foam.visible_shadow = False
    def update(self, f, level, slosh=1.0):
        T = self.T; nx = self.nx; xs = (T["x0"] + 0.02, WALL_X - 0.08)
        if level < 0.005:
            self.o.hide_render = True; self.foam.hide_render = True; return
        self.o.hide_render = False; self.foam.hide_render = False
        zb = T["z0"]; ztop = []
        for i in range(nx + 1):
            y = T["y0"] + (T["y1"] - T["y0"]) * i / nx
            w = 0.05 * slosh * (math.sin(y * 2.3 + f * 0.42) + 0.6 * math.sin(y * 5.1 - f * 0.67) + 0.4 * math.sin(y * 9.7 + f * 0.9))
            ztop.append(min(T["z1"], zb + level + w))
        V = []; Fc = []
        for i in range(nx + 1):
            y = T["y0"] + (T["y1"] - T["y0"]) * i / nx
            V += [(xs[0], y, zb), (xs[0], y, ztop[i]), (xs[1], y, ztop[i]), (xs[1], y, zb)]
        for i in range(nx):
            a, b = 4 * i, 4 * (i + 1)
            Fc += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2)]
        me = self.o.data; me.clear_geometry(); me.from_pydata(V, [], Fc); me.update()
        FV = []; FF = []
        for i in range(nx + 1):
            y = T["y0"] + (T["y1"] - T["y0"]) * i / nx; z = ztop[i]
            FV += [(xs[0] - 0.01, y, z - 0.035), (xs[0] - 0.01, y, z + 0.012)]
        for i in range(nx): FF.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        me = self.foam.data; me.clear_geometry(); me.from_pydata(FV, [], FF); me.update()
        self.top = ztop
    def surface_z(self, y):
        T = self.T; u = (y - T["y0"]) / (T["y1"] - T["y0"]); i = max(0, min(self.nx, int(round(u * self.nx)))); return self.top[i]


def door_leaf():
    """the door: a panelled wood leaf with a frosted window, hinged on its +y edge, swinging OUT (to +x)"""
    wood = S.flat_mat("door_wood", "#6a3c20", 0.42, coat=0.35); frost = S.flat_mat("door_frost", "#f4ecd8", 0.3, emit=1.2)
    br = S.flat_mat("door_knob", "#d8aa48", 0.2, metal=1.0)
    root = bpy.data.objects.new("door_hinge", None); bpy.context.scene.collection.objects.link(root)
    root.location = (WALL_X + 0.02, DOOR_Y + DOOR_W / 2 - 0.02, 0.0); root.rotation_mode = "XYZ"
    mb = P.MB(); fr = P.MB(); kn = P.MB(); w = DOOR_W - 0.04
    P.box(mb, (0, -w / 2, DOOR_H / 2 - 0.02), (0.05, w, DOOR_H - 0.06), bevel=0.01)
    for zz in (0.55, 1.15): P.box(mb, (-0.03, -w / 2, zz), (0.02, w * 0.72, 0.45), bevel=0.01)
    P.box(fr, (-0.03, -w / 2, 1.85), (0.01, w * 0.7, 0.6))
    P.box(kn, (-0.07, -w + 0.12, 1.05), (0.06, 0.06, 0.06), bevel=0.02)
    for b_, nm, m_ in ((mb, "door_leaf", wood), (fr, "door_window", frost), (kn, "door_knob", br)):
        b_.build(nm, [m_], root, sharp=30)
    return root


def drift_papers(groups, NF, seed=3):
    """real drifting slips (instanced from the set's slip collections): each falls slowly, side-slips and tumbles, and is
    keyed every frame (nothing hangs frozen). groups: [(centre, (sx, sy, sz), n)]"""
    cols = [bpy.data.collections.get("slipc%d" % k) for k in range(5)]
    cols = [c for c in cols if c]
    rng = random.Random(seed); out = []
    for gi, (c, sz, n) in enumerate(groups):
        for i in range(n):
            e = bpy.data.objects.new("drift", None); e.instance_type = "COLLECTION"; e.instance_collection = rng.choice(cols)
            bpy.context.scene.collection.objects.link(e); e.rotation_mode = "XYZ"
            p0 = Vector((c[0] + rng.uniform(-0.5, 0.5) * sz[0], c[1] + rng.uniform(-0.5, 0.5) * sz[1], c[2] + rng.uniform(-0.5, 0.5) * sz[2]))
            vz = rng.uniform(0.010, 0.022); ph = rng.uniform(0, 6.28); T = rng.uniform(26, 44); amp = rng.uniform(0.15, 0.35)
            spin = Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(-0.08, 0.08)))
            s_ = rng.uniform(0.9, 1.3); e.scale = (s_, s_, s_)
            p0.z += vz * NF * 0.45   # they start higher and fall through the box over the shot (no wrap-around jumps)
            for f in range(1, NF + 1, 2):
                z = p0.z - vz * f
                if z <= 0.006:   # landed: it lies flat on the floor
                    e.location.z = 0.006; e.rotation_euler = (0, 0, spin.z * f + ph)
                else:
                    e.location = (p0.x + amp * math.sin(2 * math.pi * f / T + ph), p0.y + amp * 0.6 * math.cos(2 * math.pi * f / (T * 1.3) + ph), z)
                    e.rotation_euler = (0.9 * math.sin(2 * math.pi * f / T + ph) + spin.x * f, 0.5 * math.cos(2 * math.pi * f / T + ph) + spin.y * f, spin.z * f + ph)
                e.keyframe_insert("location", frame=f); e.keyframe_insert("rotation_euler", frame=f)
            out.append(e)
    return out
