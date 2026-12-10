"""01 salted cows r2: background farm buildings so every frame is busy (user 2026-11-28: "put a barn in the background").
Code-built from local CC0 textures (box-projected), each with a thin ink outline like the cows:
barn (gambrel roof, red siding, white trim X-doors, hayloft), farmhouse (gable roof, porch, windows, chimney),
windmill (lattice tower, bladed wheel, tail vane), water tower (stave tank on braced legs), silo, hay stacks.
Every builder: f(loc=(x, y, z), rot_z, s=scale) -> root empty."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(HERE, "cow3d")):
    if p not in sys.path: sys.path.insert(0, p)
import props_lib as P
import toon_cow as TC


def _m(name, tex, col, size=1.5, rough=0.85, contrast=0.7, metal=0.0, mottle=0.3):
    return P.tex_mat("farm_" + name, tex, col, proj="BOX", size=size, rough=rough, contrast=contrast, metal=metal, mottle=mottle, bump=0.25)


def _root(name, loc, rot_z, s):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.location = loc; e.rotation_euler = (0, 0, rot_z); e.scale = (s, s, s); return e


def _obj(name, bm, mats, parent, ink=0.03, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    if ink: TC.add_ink(o, ink)
    return o


def _box(bm, c, size, M=None, mi=0):
    """axis box (centre, size) through matrix M into bm"""
    M = M or Matrix.Identity(4); r = bmesh.ops.create_cube(bm, size=1.0)
    vs = r["verts"]
    for v in vs:
        v.co = M @ Vector((c[0] + v.co.x * size[0], c[1] + v.co.y * size[1], c[2] + v.co.z * size[2]))
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
    return vs


def _prism(bm, prof, y0, y1, mi=0, M=None):
    """polygon prof [(x, z)] (counter-clockwise seen from -y) extruded from y0 to y1"""
    M = M or Matrix.Identity(4)
    a = [bm.verts.new(M @ Vector((x, y0, z))) for (x, z) in prof]; b = [bm.verts.new(M @ Vector((x, y1, z))) for (x, z) in prof]
    n = len(prof); fs = [bm.faces.new(a[::-1]), bm.faces.new(b)]
    for i in range(n):
        j = (i + 1) % n; fs.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    for f in fs: f.material_index = mi
    return fs


def _slab(bm, p0, p1, y0, y1, th, mi=0, over=0.0, M=None):
    """a roof slab: from point p0 (x, z) to p1 along the profile, thickness th outward (up-left normal), y0..y1"""
    p0 = Vector((p0[0], 0, p0[1])); p1 = Vector((p1[0], 0, p1[1])); d = (p1 - p0).normalized(); n = Vector((-d.z, 0, d.x))
    if n.z < 0: n = -n
    p0 = p0 - d * over; p1 = p1 + d * over
    q = [p0, p1, p1 + n * th, p0 + n * th]
    return _prism(bm, [(v.x, v.z) for v in q], y0, y1, mi, M=M)


def _shingles(bm, p0, p1, y0, y1, th, over=0.0, M=None, seed=0, course=0.3, wid=(0.2, 0.42), sth=0.035, gap=0.012, M_=3):
    """r3c (user 2026-11-29: "the roof for the barn is shiny... it needs an actual shingle texture"): real wood shingles laid
    on a roof slab - courses from the eave up to the ridge, each shingle its own width, a hair of gap, its butt kicked up off
    the course below, a little twist, one of M_ weathered tones (material index 0..M_-1)"""
    rng = random.Random(seed); M = M or Matrix.Identity(4)
    a = Vector((p0[0], 0, p0[1])); b = Vector((p1[0], 0, p1[1]))
    if a.z > b.z: a, b = b, a                                   # lay from the eave (low end) upward
    d = (b - a).normalized(); n = Vector((-d.z, 0, d.x))
    if n.z < 0: n = -n
    a = a - d * over; b = b + d * over; L = (b - a).length
    base = a + n * th; nc = max(1, int(L / course + 0.999)); kick = math.atan2(sth * 0.9, course * 1.35)
    for k in range(nc):
        s0 = k * course; ln = min(course * 1.45, L - s0 + 0.04)
        if ln <= 0.02: break
        y = y0 - rng.uniform(0, wid[1])
        while y < y1:
            w = rng.uniform(*wid); y_c = min(y + w / 2, y1 - 0.01); ww = min(w, (y1 - y)) - gap
            if ww > 0.04:
                tw = rng.uniform(-0.025, 0.025); kk = kick + rng.uniform(-0.03, 0.03)
                dd = (d * math.cos(-kk) + n * math.sin(-kk)).normalized(); nn = dd.cross(Vector((0, 1, 0))).normalized()
                if nn.dot(n) < 0: nn = -nn
                c = base + d * (s0 + ln / 2) + n * (sth * 0.5 + sth * 0.55)
                R = Matrix(((dd.x, 0, nn.x, 0), (dd.y, 1, nn.y, 0), (dd.z, 0, nn.z, 0), (0, 0, 0, 1))) @ Matrix.Rotation(tw, 4, "Z")
                Ms = M @ Matrix.Translation((c.x, y_c, c.z)) @ R
                _box(bm, (0, 0, 0), (ln, ww, sth * rng.uniform(0.8, 1.2)), M=Ms, mi=rng.randrange(M_))
            y += w
    return nc


def shingle_mats(tag, cols=("#a49482", "#8c7c6a", "#b6a48e")):
    """weathered cedar shingles: silvery-brown, three tones so the courses read board by board"""
    return [_m("shingle_%s_%d" % (tag, i), "rough_wood", c, 0.7, rough=0.92, contrast=0.85, mottle=0.45) for i, c in enumerate(cols)]


# ------------------------------------------------------------------ barn
def barn(loc, rot_z=0.0, s=1.0, color="#a83428", trim="#efe6d6", roof="#5c5f66", seed=1, name="barn", detail=True, night=False):
    root = _root(name, loc, rot_z, s)
    W, D, Hw, Hk, Hr = 10.0, 14.0, 4.6, 7.0, 8.6   # width, depth, wall, knee, ridge
    xk = W / 2 - 1.3
    prof = [(-W / 2, 0), (W / 2, 0), (W / 2, Hw), (xk, Hk), (0, Hr), (-xk, Hk), (-W / 2, Hw)]
    bm = bmesh.new(); _prism(bm, prof, -D / 2, D / 2, 0)
    _obj(name + "_body", bm, [_m("barn_" + color, "weathered_plank_siding", color, 1.6, contrast=0.8)], root, ink=0.04)
    # roof: four slabs with overhang
    bm = bmesh.new(); y0, y1 = -D / 2 - 0.45, D / 2 + 0.45
    for (a, b) in (((-W / 2 - 0.05, Hw), (-xk, Hk)), ((-xk, Hk), (0, Hr)), ((0, Hr), (xk, Hk)), ((xk, Hk), (W / 2 + 0.05, Hw))):
        _slab(bm, a, b, y0, y1, 0.22, 0, over=0.35)
    _obj(name + "_roof", bm, [_m("roof_under", "weathered_planks", "#3a3028", 1.0, rough=0.95, contrast=0.6)], root, ink=0.04)
    bm = bmesh.new()   # r3c: wood shingles over the roof boards (no more shiny tin)
    for i, (a, b) in enumerate(((((-W / 2 - 0.05, Hw), (-xk, Hk))), ((-xk, Hk), (0, Hr)), ((0, Hr), (xk, Hk)), ((xk, Hk), (W / 2 + 0.05, Hw)))):
        _shingles(bm, a, b, y0, y1, 0.22, over=0.35, seed=seed * 10 + i)
    _obj(name + "_shingles", bm, shingle_mats("barn"), root, ink=0)
    bm = bmesh.new()   # ridge cap boards
    for sx in (-1, 1): _slab(bm, (0, Hr + 0.2), (sx * 0.4, Hr + 0.2 - 0.22), y0, y1, 0.05, 0)
    _obj(name + "_ridge", bm, [_m("ridge_cap", "weathered_planks", "#5a4a3a", 1.0, contrast=0.7)], root, ink=0.02)
    # white trim: corner boards, eave boards, the big X doors and the hayloft door on the -y gable
    bm = bmesh.new(); T = 0.22
    for sx in (-1, 1):
        for sy in (-1, 1):
            _box(bm, (sx * (W / 2 + 0.02), sy * (D / 2 + 0.02), Hw / 2), (T, T, Hw))
    for sy in (-1, 1):
        yy = sy * (D / 2 + 0.06)
        for (a, b) in (((-W / 2, Hw), (-xk, Hk)), ((-xk, Hk), (0, Hr)), ((0, Hr), (xk, Hk)), ((xk, Hk), (W / 2, Hw))):
            pa, pb = Vector((a[0], yy, a[1])), Vector((b[0], yy, b[1])); c = (pa + pb) / 2; L_ = (pb - pa).length
            ang = math.atan2(pb.z - pa.z, pb.x - pa.x)
            _box(bm, (0, 0, 0), (L_ + 0.3, 0.12, T), Matrix.Translation(c) @ Matrix.Rotation(-ang, 4, "Y"))
        # door frame + X brace
        dw, dh = 4.2, 3.6
        for (cx, sz) in ((-dw / 2, (T, 0.14, dh)), (dw / 2, (T, 0.14, dh)), (0, (dw + T, 0.14, T))):
            _box(bm, (cx, yy - sy * 0.04, (dh if sz[2] == T else dh / 2)), sz)
        _box(bm, (0, yy - sy * 0.04, dh / 2), (T * 0.8, 0.14, dh))
        for half in (-1, 1):
            cx = half * dw / 4; dl = math.hypot(dw / 2, dh); ang = math.atan2(dh, dw / 2)
            for sgn in (-1, 1):
                _box(bm, (0, 0, 0), (dl, 0.12, T * 0.75), Matrix.Translation((cx, yy - sy * 0.06, dh / 2)) @ Matrix.Rotation(sgn * ang, 4, "Y"))
        # hayloft door
        _box(bm, (0, yy - sy * 0.04, Hw + 1.15), (1.9, 0.14, T)); _box(bm, (0, yy - sy * 0.04, Hw - 0.35 + 0.0), (1.9, 0.14, T))
        for cx in (-0.95, 0.95): _box(bm, (cx, yy - sy * 0.04, Hw + 0.4), (T, 0.14, 1.75))
    _obj(name + "_trim", bm, [_m("trim_" + trim, "weathered_planks", trim, 1.2, contrast=0.5, mottle=0.15)], root, ink=0.025)
    # dark door recess + hayloft opening
    bm = bmesh.new()
    for sy in (-1, 1):
        yy = sy * (D / 2 + 0.01); _box(bm, (0, yy, 1.8), (4.1, 0.04, 3.5)); _box(bm, (0, yy, Hw + 0.4), (1.7, 0.04, 1.4))
    _obj(name + "_dark", bm, [_m("barn_door_dark", "weathered_planks", "#5a2018", 1.2, contrast=0.6)], root, ink=0)
    # cupola on the ridge
    bm = bmesh.new(); _box(bm, (0, 0, Hr + 0.6), (1.2, 1.2, 1.2)); _prism(bm, [(-0.85, Hr + 1.2), (0.85, Hr + 1.2), (0, Hr + 1.9)], -0.85, 0.85)
    _obj(name + "_cupola", bm, [_m("barn_" + color, "weathered_plank_siding", color, 1.6, contrast=0.8)], root, ink=0.025)
    if detail: barn_detail(root, name, W, D, Hw, Hk, Hr, xk, color, trim, seed, night)
    return root


def _hexc(h, f=0.72):
    h = h.lstrip("#"); return "#%02x%02x%02x" % tuple(int(int(h[i:i + 2], 16) * f) for i in (0, 2, 4))


def barn_detail(root, name, W, D, Hw, Hk, Hr, xk, color, trim, seed, night):
    """r3 (user: the barn needs to be a lot more detailed, a lot more textured): board-and-batten strips, a fieldstone
    foundation, trimmed windows, a hay hood with pulley + hanging bale, hay spilling from the loft, a lean-to shed with
    bales and a spare wheel, lanterns by the doors, tools leaning on the wall, a weathervane, a ridge cap."""
    rng = random.Random(seed * 31 + 7)
    def zprof(x):   # gable height at x
        ax = abs(x)
        if ax >= W / 2: return Hw
        if ax >= xk: return Hw + (Hk - Hw) * (W / 2 - ax) / (W / 2 - xk)
        return Hk + (Hr - Hk) * (xk - ax) / xk
    # battens (darker than the siding, every 0.55 m) on all four walls, clear of doors and the loft
    bt = P.MB(); z0 = 0.5
    for sx in (-1, 1):
        y = -D / 2 + 0.3
        while y < D / 2 - 0.2:
            if not any(abs(y - wy) < 0.62 for wy in (-4.2, 0.0, 4.2)):
                P.box(bt, (sx * (W / 2 + 0.035), y, (z0 + Hw) / 2), (0.05, 0.075, Hw - z0), bevel=0.01, grain=2, jitter=0.004, seed=int(y * 10))
            y += 0.55
    for sy in (-1, 1):
        x = -W / 2 + 0.3
        while x < W / 2 - 0.2:
            zt = zprof(x) - 0.1; zb = 3.75 if abs(x) < 2.25 else z0
            if abs(x) < 1.1: zb = max(zb, Hw + 1.3)
            if zt - zb > 0.3: P.box(bt, (x, sy * (D / 2 + 0.035), (zb + zt) / 2), (0.075, 0.05, zt - zb), bevel=0.01, grain=2, jitter=0.004, seed=int(x * 10))
            x += 0.55
    bt.build(name + "_battens", [P.M_wood("barn_batten_" + color, _hexc(color, 0.78), tex="weathered_planks", size=0.7, contrast=0.9, mottle=0.4)], root, sharp=40)
    # fieldstone foundation: two rough courses of grey-brown stones round the whole base (gables skip the door)
    st = P.MB(); sm = P.tex_mat("barn_stone", os.path.join(P.ASSETS, "stone_01", "textures", "stone_01_diff_1k.jpg"), "#8a8274", contrast=0.6, size=0.35, proj="BOX", rough=0.85, bump=0.35, mottle=0.4)
    def course(axis, sgn, a0, a1):
        for zc, hh in ((0.13, 0.27), (0.4, 0.24)):
            t = a0
            while t < a1 - 0.05:
                w = min(rng.uniform(0.32, 0.62), a1 - t); c = t + w / 2; hz = hh * rng.uniform(0.85, 1.05)
                pos = (sgn * (W / 2 + 0.05), c, zc) if axis == "x" else (c, sgn * (D / 2 + 0.05), zc)
                sz = (0.3, w - 0.025, hz) if axis == "x" else (w - 0.025, 0.3, hz)
                P.box(st, pos, sz, bevel=0.05, bsegs=2, jitter=0.02, seed=rng.randint(0, 999)); t += w
    for sg in (-1, 1):
        course("x", sg, -D / 2 - 0.2, D / 2 + 0.2)
        course("y", sg, -W / 2 - 0.2, -2.15); course("y", sg, 2.15, W / 2 + 0.2)
    st.build(name + "_stones", [sm], root, sharp=60)
    # windows on the long walls: dark pane, white frame, cross muntins
    wp = bmesh.new(); wt = P.MB()
    for sx in (-1, 1):
        for y in (-4.2, 0.0, 4.2):
            x_ = sx * (W / 2 + 0.03); _box(wp, (x_, y, 2.55), (0.04, 0.95, 1.05))
            for (dy, dz, sy_, sz_) in ((0, 0.6, 1.2, 0.14), (0, -0.6, 1.25, 0.16), (-0.55, 0, 0.13, 1.2), (0.55, 0, 0.13, 1.2), (0, 0, 0.05, 1.05), (0, 0, 0.95, 0.05)):
                P.box(wt, (x_ + sx * 0.04, y + dy, 2.55 + dz), (0.06, sy_, sz_), bevel=0.008)
    _obj(name + "_panes", wp, [_m("window", "weathered_planks", "#1c2228", 1.0, rough=0.25, contrast=0.3)], root, ink=0)
    wt.build(name + "_wtrim", [_m("trim_" + trim, "weathered_planks", trim, 1.2, contrast=0.5, mottle=0.15)], root, sharp=40)
    # hay hood on the front gable + pulley beam, rope, hook and a bale on the way up
    fy = -D / 2; hb = bmesh.new()
    _prism(hb, [(-0.75, Hr - 0.55), (0.75, Hr - 0.55), (0, Hr + 0.25)], fy - 1.35, fy + 0.1)
    _obj(name + "_hood", hb, [_m("roof_hood", "rusty_metal_04", "#5c5f66", 2.0, rough=0.55, contrast=0.6, metal=0.3)], root, ink=0.025)
    wd, ir, rp = P.MB(), P.MB(), P.MB()
    P.box(wd, (0, fy - 0.6, Hr - 0.75), (0.16, 1.5, 0.18), bevel=0.012)
    P.lathe(ir, [(0, -0.03), (0.13, -0.03), (0.13, 0.03), (0, 0.03)], 20, M=Matrix.Translation((0, fy - 1.2, Hr - 0.95)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    P.tube(ir, (0, fy - 1.2, Hr - 0.83), (0, fy - 1.2, Hr - 0.75), 0.015, segs=6)
    bale_z = Hw - 0.6
    P.tube(rp, (0.13, fy - 1.2, Hr - 0.95), (0.13, fy - 1.2, bale_z + 0.42), 0.012, segs=6)
    P.tube(rp, (-0.13, fy - 1.2, Hr - 0.95), (-0.25, fy - 0.6, Hw - 0.3), 0.012, segs=6)
    wd.build(name + "_pulley_w", [P.M_wood("shed_post", "#6a4e38", tex="rough_wood", size=0.8, contrast=0.8)], root, sharp=40)
    rp.build(name + "_rope", [P.rope_mat("barn_rope")], root, sharp=40)
    ir.build(name + "_pulley_i", [P.iron_mat("barn_iron", rust_amt=0.5)], root, sharp=40)
    P.straw_bale((0.13, fy - 1.2, bale_z), rot=0.2, radius=0.2, length=0.8, parent=root, name=name + "_hangbale", seed=seed + 3)
    # loose hay spilling out of the loft opening and heaped by the door
    hy = bmesh.new()
    for (cx, cy, cz, rx, ry, rz) in ((0, fy - 0.12, Hw - 0.25, 0.7, 0.25, 0.22), (2.9, fy - 0.9, 0.0, 1.0, 0.8, 0.45), (-3.2, fy - 0.7, 0.0, 0.7, 0.6, 0.3)):
        r_ = bmesh.ops.create_icosphere(hy, subdivisions=3, radius=1.0)
        for v in r_["verts"]:
            n_ = noise.noise(v.co * 2.5 + Vector((cx, cy, 0)))
            v.co = Vector((cx + v.co.x * rx * (1 + 0.25 * n_), cy + v.co.y * ry * (1 + 0.25 * n_), cz + max(-0.02, v.co.z) * rz * (1 + 0.3 * n_)))
    _obj(name + "_hay", hy, [P.M_straw("barn_hay")], root, ink=0.012, smooth=True)
    # lean-to shed along the +x wall: posts, a skillion roof, bales and a spare wheel under it
    ls = P.MB(); x1 = W / 2 + 3.0
    for y in (-3.8, 0.0, 3.8): P.box(ls, (x1, y, 1.4), (0.16, 0.16, 2.8), bevel=0.012, jitter=0.01, seed=int(y))
    P.box(ls, (x1, 0, 2.8), (0.18, 7.9, 0.18), bevel=0.012)
    ls.build(name + "_shed_posts", [P.M_wood("shed_post", "#6a4e38", tex="rough_wood", size=0.8, contrast=0.8)], root, sharp=40)
    rb = bmesh.new(); _slab(rb, (W / 2, Hw - 0.35), (x1 + 0.4, 2.75), -4.2, 4.2, 0.12, 0)
    _obj(name + "_shed_roof", rb, [_m("roof_shed", "rusty_metal_04", "#6a5c56", 1.8, rough=0.6, contrast=0.7, metal=0.25)], root, ink=0.03)
    P.bale_stack((W / 2 + 1.4, 1.6, 0), math.pi / 2, radius=0.3, length=1.1, layers=(3, 2, 1), seed=seed + 5, parent=root, name=name + "_bales1")
    P.bale_stack((W / 2 + 1.5, -2.3, 0), math.pi / 2 + 0.1, radius=0.3, length=1.1, layers=(2, 1), seed=seed + 6, parent=root, name=name + "_bales2")
    ww, wi = P.MB(), P.MB()
    P._wheel_into(ww, wi, Vector((0, 0, 0)), 0.62, spokes=12, width=0.08, seed=0.2)
    wo = P._root(name + "_spare_wheel", (x1 - 0.25, -0.6, 0.62), parent=root); wo.rotation_euler = (0.0, 0.18, math.pi / 2)
    ww.build(name + "_wheel_w", [P.M_wood("shed_post", "#6a4e38", tex="rough_wood", size=0.8, contrast=0.8), P.endgrain_mat("barrow_end")], wo, sharp=40)
    wi.build(name + "_wheel_i", [P.iron_mat("barn_iron", rust_amt=0.5)], wo, sharp=40)
    # lanterns on iron arms either side of the front doors (lit at night)
    for sx in (-1, 1):
        ar = P.MB(); P.sweep(ar, [(sx * 2.45, fy - 0.02, 3.3), (sx * 2.45, fy - 0.45, 3.3), (sx * 2.45, fy - 0.45, 3.18)], 0.018, segs=6)
        ar.build(name + "_larm%d" % (sx + 1), [P.iron_mat("barn_iron", rust_amt=0.5)], root, sharp=40)
        P.lantern((sx * 2.45, fy - 0.45, 2.88), 0.0, height=0.3, lit=night, strength=25.0, parent=root, name=name + "_lantern%d" % (sx + 1))
    # tools leaning on the front wall: pitchfork, shovel, rake
    tw, ti = P.MB(), P.MB()
    for x_, kind in ((-3.0, "fork"), (-3.45, "shovel"), (3.3, "rake")):
        base = Vector((x_, fy - 0.5, 0.0)); top = Vector((x_ + 0.15, fy - 0.06, 1.55)); hd = base + Vector((0, 0, 0.3))
        P.tube(tw, hd, top, 0.018, segs=8)
        if kind == "fork":
            for t in (-0.09, -0.03, 0.03, 0.09): P.tube(ti, hd + Vector((t, 0, 0)), hd + Vector((t * 1.2, -0.06, -0.32)), 0.007, segs=5)
            P.tube(ti, hd + Vector((-0.1, 0, 0)), hd + Vector((0.1, 0, 0)), 0.01, segs=5)
        elif kind == "shovel":
            P.box(ti, hd + Vector((0, -0.02, -0.15)), (0.24, 0.02, 0.3), bevel=0.01)
        else:
            P.tube(ti, hd + Vector((-0.22, 0, 0)), hd + Vector((0.22, 0, 0)), 0.012, segs=5)
            for t in range(9): P.tube(ti, hd + Vector((-0.2 + t * 0.05, 0, 0)), hd + Vector((-0.2 + t * 0.05, -0.05, -0.08)), 0.005, segs=4)
    tw.build(name + "_tool_w", [P.M_wood("tool_handle", "#a07a52", tex="rough_wood", size=0.4)], root, sharp=40)
    ti.build(name + "_tool_i", [P.iron_mat("barn_iron", rust_amt=0.5)], root, sharp=40)
    # r3b (user 2026-11-29: "the barn could be better... a really plain image"): the front gable gets a working life -
    # warm light leaking through the door seams at night, a ladder up to the loft, milk cans, a barrel and feed sacks by
    # the doors, a lucky horseshoe over them, a coiled rope on a peg and a wagon wheel leaning on the wall
    xw, xi, xr, xc = P.MB(), P.MB(), P.MB(), P.MB()
    lb = Vector((1.75, fy - 1.15, 0.0)); lt = Vector((1.35, fy - 0.1, Hw + 0.35))   # ladder to the loft
    for sx_ in (-0.24, 0.24): P.tube(xw, lb + Vector((sx_, 0, 0)), lt + Vector((sx_, 0, 0)), 0.035, segs=6)
    for k in range(1, 16):
        q = lb.lerp(lt, k / 16.0); P.tube(xw, q + Vector((-0.24, 0, 0)), q + Vector((0.24, 0, 0)), 0.022, segs=6)
    can = [(0.0, 0.0), (0.16, 0.0), (0.17, 0.03), (0.17, 0.42), (0.11, 0.53), (0.095, 0.6), (0.125, 0.62), (0.125, 0.66), (0.0, 0.66)]
    for (cx, cy, rz) in ((-2.62, fy - 0.45, 0.3), (-2.24, fy - 0.72, 1.1), (-2.95, fy - 0.85, 2.0)):
        P.lathe(xi, can, 24, M=Matrix.Translation((cx, cy, 0.0)) @ Matrix.Rotation(rz, 4, "Z"))
        P.tube(xi, (cx - 0.12, cy, 0.62), (cx + 0.12, cy, 0.62), 0.012, segs=5)   # carry handle
    brl = [(0.0, 0.0), (0.27, 0.0), (0.3, 0.12), (0.33, 0.45), (0.3, 0.78), (0.27, 0.9), (0.0, 0.9)]
    for (bx, by) in ((4.0, fy - 0.62),):
        P.lathe(xw, brl, 28, M=Matrix.Translation((bx, by, 0.0)))
        for hz, hr in ((0.1, 0.3), (0.3, 0.33), (0.6, 0.33), (0.8, 0.29)):
            P.lathe(xi, [(hr + 0.004, hz - 0.02), (hr + 0.012, hz), (hr + 0.004, hz + 0.02)], 28, M=Matrix.Translation((bx, by, 0.0)))
    sk = bmesh.new()   # slumped feed sacks
    for (sx2, sy2, sr, sh) in ((2.7, fy - 0.55, 0.26, 0.42), (2.95, fy - 0.95, 0.24, 0.36), (2.55, fy - 1.0, 0.22, 0.3)):
        r_ = bmesh.ops.create_icosphere(sk, subdivisions=3, radius=1.0)
        for v in r_["verts"]:
            n_ = noise.noise(v.co * 1.8 + Vector((sx2, sy2, 0)))
            v.co = Vector((sx2 + v.co.x * sr * (1 + 0.15 * n_), sy2 + v.co.y * sr * 0.8, sh * 0.5 + v.co.z * sh * 0.5 * (1 + 0.2 * n_)))
    _obj(name + "_sacks", sk, [P.M_canvas("feed_sack", "#cdbb92")], root, ink=0.012, smooth=True)
    hs = [(math.cos(a) * 0.14, fy - 0.1, 3.88 - math.sin(a) * 0.14) for a in [math.radians(-30 + 240 * t / 14.0) for t in range(15)]]
    P.sweep(xi, hs, 0.018, segs=6)                                                 # lucky horseshoe over the doors
    P.box(xw, (-3.95, fy - 0.12, 2.55), (0.06, 0.18, 0.06))                        # a peg with a coiled rope
    for k in range(4):
        rr = 0.26 - 0.015 * k
        P.sweep(xr, [(-3.95 + math.cos(a) * rr * 0.8, fy - 0.15 - 0.015 * k, 2.3 + math.sin(a) * rr) for a in [6.2832 * t / 24.0 for t in range(25)]], 0.016, segs=6)
    ww2, wi2 = P.MB(), P.MB()
    P._wheel_into(ww2, wi2, Vector((0, 0, 0)), 0.62, spokes=12, width=0.08, seed=0.4)
    wo2 = P._root(name + "_wall_wheel", (-4.55, fy - 0.24, 0.62), parent=root); wo2.rotation_euler = (-0.2, 0.0, 0.08)
    ww2.build(name + "_wwheel_w", [P.M_wood("shed_post", "#6a4e38", tex="rough_wood", size=0.8, contrast=0.8), P.endgrain_mat("barrow_end")], wo2, sharp=40)
    wi2.build(name + "_wwheel_i", [P.iron_mat("barn_iron", rust_amt=0.5)], wo2, sharp=40)
    xw.build(name + "_extras_w", [P.M_wood("barrel_wood", "#7a5434", tex="rough_wood", size=0.6, contrast=0.85)], root, sharp=40)
    xi.build(name + "_extras_i", [P.solid_mat("milk_can", "#b4b8bc", rough=0.32, metal=0.9)], root, sharp=40)
    xr.build(name + "_extras_rope", [P.rope_mat("barn_rope")], root, sharp=40)
    if night:   # warm lamplight leaking through the door seams and under the doors
        lk = P.MB()
        for x_ in (-1.93, -0.12, 0.12, 1.93): P.box(lk, (x_, fy - 0.03, 1.8), (0.035, 0.02, 3.4))
        P.box(lk, (0, fy - 0.03, 0.04), (4.0, 0.02, 0.05))
        lk.build(name + "_leak", [P.solid_mat("door_leak", "#ffb060", emit="#ffb060", estr=9.0)], root, sharp=40)
    # weathervane on the cupola + a ridge cap
    vv = P.MB(); vz = Hr + 1.9
    P.tube(vv, (0, 0, vz), (0, 0, vz + 1.1), 0.02, segs=6)
    for (dx, dy) in ((1, 0), (0, 1)): P.tube(vv, (-0.35 * dx, -0.35 * dy, vz + 0.55), (0.35 * dx, 0.35 * dy, vz + 0.55), 0.012, segs=5)
    P.tube(vv, (-0.5, 0, vz + 0.9), (0.45, 0, vz + 0.9), 0.012, segs=5)
    P.box(vv, (-0.48, 0, vz + 0.9), (0.06, 0.012, 0.22)); P.box(vv, (0.1, 0, vz + 1.02), (0.36, 0.012, 0.26), bevel=0.005)
    P.box(vv, (0.3, 0, vz + 1.16), (0.12, 0.012, 0.14), bevel=0.005)
    vv.build(name + "_vane", [P.iron_mat("vane_iron", color="#2a2622", rust_amt=0.25)], root, sharp=40)
    rc = bmesh.new(); _box(rc, (0, 0, Hr + 0.18), (0.45, D + 1.0, 0.1))
    _obj(name + "_ridge", rc, [_m("roof_ridge", "rusty_metal_04", "#4a4c52", 1.5, rough=0.5, metal=0.4)], root, ink=0.02)


# ------------------------------------------------------------------ farmhouse
def farmhouse(loc, rot_z=0.0, s=1.0, color="#d8cba8", trim="#f2ede2", roof="#6a4038", name="house", night=False, seed=4):
    """r3c (user 2026-11-29: "the cabin... does not look very good... there needs to be more texture on that cabin"): a proper
    frontier log cabin. Hewn logs saddle-notched at the corners (end grain showing), chinking between them, a dry-stone
    footing, wood-shingle roof with a ridge cap, a big fieldstone chimney, a deep porch (plank deck, hewn posts, rail,
    steps, its own shingled roof), a plank door with iron strap hinges, framed windows with muntins, open shutters and
    curtains (lamplit at night), and the life around it: firewood stacked under the eave, a chopping stump with an axe,
    a bench, barrels, a wash tub, a hanging lantern, a horseshoe over the door."""
    root = _root(name, loc, rot_z, s); rng = random.Random(seed)
    W, D, Hw = 8.4, 6.2, 2.95; RISE = 2.15; Hr = Hw + RISE; R_ = 0.165; STEP = 0.3; Z0 = 0.42
    lg, ck, st, wd, ir, tr = P.MB(), P.MB(), P.MB(), P.MB(), P.MB(), P.MB()
    door = (0.3, 1.05, 2.05); wins = [(-2.45, 1.05), (2.65, 1.05)]; wz0, wz1 = 0.95, 2.05   # (centre x, width); sill/head heights
    def gaps_x(z):   # front wall openings at height z -> spans to skip
        out = []
        if z < door[2] + 0.12: out.append((door[0] - door[1] / 2 - 0.08, door[0] + door[1] / 2 + 0.08))
        if wz0 - 0.1 < z < wz1 + 0.12: out += [(c - w / 2 - 0.08, c + w / 2 + 0.08) for (c, w) in wins]
        return sorted(out)
    def log_run(a, b, z, axis, cross, front=False):
        """one hewn log from a to b along axis ('x' or 'y') at height z, cross = the other coordinate"""
        spans = [(a, b)]
        if front:
            spans = []; cur = a
            for (g0, g1) in gaps_x(z):
                if g0 > cur: spans.append((cur, g0))
                cur = max(cur, g1)
            if cur < b: spans.append((cur, b))
        for (u0, u1) in spans:
            if u1 - u0 < 0.15: continue
            r = R_ * rng.uniform(0.92, 1.08)
            p0 = (u0, cross, z) if axis == "x" else (cross, u0, z); p1 = (u1, cross, z) if axis == "x" else (cross, u1, z)
            P.tube(lg, p0, p1, r, segs=10, mi=0, mi_cap=1, rot=rng.uniform(0, 6.28))
    nl = int((Hw - Z0) / STEP) + 1
    for k in range(nl):   # walls: front/back logs on even courses, side logs half a course up; ends run past the corners
        z = Z0 + k * STEP
        log_run(-W / 2 - 0.38, W / 2 + 0.38, z, "x", -D / 2, front=True); log_run(-W / 2 - 0.38, W / 2 + 0.38, z, "x", D / 2)
        zs = z + STEP / 2
        if zs < Hw + 0.05:
            for sx in (-1, 1):
                log_run(-D / 2 - 0.38, D / 2 + 0.38, zs, "y", sx * W / 2)
    z = Hw + STEP / 2   # gable ends: shortening logs up to the ridge
    while z < Hr - 0.25:
        half = (D / 2 + 0.45) * (1 - (z - Hw) / RISE)
        for sx in (-1, 1): log_run(-half, half, z, "y", sx * W / 2)
        z += STEP
    for k in range(nl):   # chinking: pale mortar in the seams between the logs (set back in the wall)
        zc = Z0 + k * STEP + STEP / 2
        for sy in (-1, 1): P.box(ck, (0, sy * (D / 2 - 0.02), zc), (W, 0.18, 0.09))
        for sx in (-1, 1): P.box(ck, (sx * (W / 2 - 0.02), 0, zc - STEP / 2), (0.18, D, 0.09))
    for i in range(int((W + D) * 2 / 0.55)):   # dry-stone footing
        t = i * 0.55; side = 0
        per = [(W, (-W / 2, -D / 2), (1, 0)), (D, (W / 2, -D / 2), (0, 1)), (W, (W / 2, D / 2), (-1, 0)), (D, (-W / 2, D / 2), (0, -1))]
        for (L_, o_, d_) in per:
            if t < L_: x_ = o_[0] + d_[0] * t; y_ = o_[1] + d_[1] * t; break
            t -= L_
        P.box(st, (x_, y_, 0.16), (rng.uniform(0.42, 0.6), rng.uniform(0.36, 0.5), rng.uniform(0.3, 0.42)), bevel=0.06, bsegs=2, jitter=0.03, seed=i)
    # chimney: a tapering fieldstone stack on the +x gable
    zc = 0.0; cx = W / 2 + 0.55; i = 0
    while zc < Hr + 0.9:
        k_ = 1.0 - 0.35 * min(1.0, zc / Hr); wy = 1.25 * k_ if zc < Hr * 0.6 else 0.85; wx = 1.0 * k_ if zc < Hr * 0.6 else 0.75
        hh = rng.uniform(0.2, 0.32); xx = -wx / 2
        while xx < wx / 2 - 0.05:
            sw = rng.uniform(0.22, 0.42); sw = min(sw, wx / 2 - xx)
            for sy in (-1, 1): P.box(st, (cx + xx + sw / 2, sy * wy / 2, zc + hh / 2), (sw - 0.02, 0.2, hh - 0.02), bevel=0.04, bsegs=2, jitter=0.02, seed=i); i += 1
            xx += sw
        yy = -wy / 2
        while yy < wy / 2 - 0.05:
            sw = min(rng.uniform(0.22, 0.42), wy / 2 - yy)
            P.box(st, (cx + wx / 2, yy + sw / 2, zc + hh / 2), (0.2, sw - 0.02, hh - 0.02), bevel=0.04, bsegs=2, jitter=0.02, seed=i); i += 1
            yy += sw
        zc += hh
    P.box(st, (cx, 0, Hr + 0.95), (0.95, 1.0, 0.12), bevel=0.03)
    # roof: boards + shingles + ridge cap (profile in (y, z), run along x)
    RX = Matrix.Rotation(math.pi / 2, 4, "Z")
    rb = bmesh.new(); sh = bmesh.new()
    for (a, b) in (((-D / 2 - 0.55, Hw - 0.05), (0, Hr)), ((0, Hr), (D / 2 + 0.55, Hw - 0.05))):
        _slab(rb, a, b, -W / 2 - 0.6, W / 2 + 0.6, 0.12, 0, over=0.05, M=RX)
        _shingles(sh, a, b, -W / 2 - 0.6, W / 2 + 0.6, 0.12, over=0.05, M=RX, seed=seed + len(sh.verts), course=0.26, wid=(0.16, 0.34))
    for sx in (-1, 1): _slab(rb, (0, Hr + 0.18), (sx * 0.35, Hr + 0.02), -W / 2 - 0.6, W / 2 + 0.6, 0.05, 0, M=RX)
    _obj(name + "_roof", rb, [_m("cabin_roofboard", "weathered_planks", "#4a3a2c", 1.0, contrast=0.7)], root, ink=0.03)
    _obj(name + "_shingles", sh, shingle_mats("cabin", ("#a08c74", "#8a7862", "#b29c80")), root, ink=0)
    # porch: deck, posts, beam, rail + balusters, steps, its own roof
    PD = 2.1; py0 = -D / 2 - PD
    for k in range(int(W / 0.2)):
        P.box(wd, (-W / 2 + 0.1 + k * 0.2, -D / 2 - PD / 2, 0.38), (0.185, PD, 0.05), bevel=0.006, grain=1, jitter=0.006, seed=k)
    for x_ in (-W / 2 + 0.2, -1.4, 1.9, W / 2 - 0.2):
        P.box(wd, (x_, py0 + 0.15, 1.6), (0.2, 0.2, 2.5), bevel=0.02, grain=2, jitter=0.01, seed=int(x_ * 10))
        P.box(st, (x_, py0 + 0.15, 0.17), (0.42, 0.42, 0.34), bevel=0.05, bsegs=2, jitter=0.03, seed=int(x_ * 7))
    P.box(wd, (0, py0 + 0.15, 2.88), (W + 0.3, 0.22, 0.2), bevel=0.02, grain=0)
    for x_a, x_b in ((-W / 2 + 0.2, -1.4), (1.9, W / 2 - 0.2)):
        P.box(wd, ((x_a + x_b) / 2, py0 + 0.15, 1.28), (x_b - x_a, 0.1, 0.08), bevel=0.01, grain=0)
        n_b = int((x_b - x_a) / 0.28)
        for j in range(1, n_b): P.box(wd, (x_a + j * (x_b - x_a) / n_b, py0 + 0.15, 0.84), (0.05, 0.05, 0.84), bevel=0.006, grain=2)
    for j in range(3): P.box(wd, (0.25, py0 - 0.18 - j * 0.3, 0.28 - j * 0.12), (1.6, 0.3, 0.06), bevel=0.008, grain=0, seed=40 + j)
    pr = bmesh.new(); ps = bmesh.new()
    _slab(pr, (py0 - 0.35, 2.85), (-D / 2 + 0.05, Hw + 0.15), -W / 2 - 0.25, W / 2 + 0.25, 0.08, 0, M=RX)
    _shingles(ps, (py0 - 0.35, 2.85), (-D / 2 + 0.05, Hw + 0.15), -W / 2 - 0.25, W / 2 + 0.25, 0.08, M=RX, seed=seed + 77, course=0.26, wid=(0.16, 0.34))
    _obj(name + "_porchroof", pr, [_m("cabin_roofboard", "weathered_planks", "#4a3a2c", 1.0, contrast=0.7)], root, ink=0.025)
    _obj(name + "_porchshingles", ps, shingle_mats("cabin", ("#a08c74", "#8a7862", "#b29c80")), root, ink=0)
    # door: planks + battens, strap hinges, latch; frame boards
    dx0 = door[0] - door[1] / 2
    for j in range(5): P.box(tr, (dx0 + 0.105 + j * 0.21, -D / 2 - 0.06, Z0 + 0.0 + door[2] / 2 - 0.2), (0.2, 0.06, door[2]), bevel=0.006, grain=2, jitter=0.004, seed=60 + j)
    for zz in (0.75, 1.75): P.box(tr, (door[0], -D / 2 - 0.1, zz), (door[1] - 0.1, 0.04, 0.12), bevel=0.005, grain=0)
    for zz in (0.75, 1.75): P.box(ir, (dx0 + 0.3, -D / 2 - 0.125, zz), (0.55, 0.015, 0.05), bevel=0.003)
    P.box(ir, (door[0] + door[1] / 2 - 0.15, -D / 2 - 0.13, 1.2), (0.16, 0.02, 0.03), bevel=0.003)
    for (c, w) in [(door[0], door[1])] + wins:   # frames
        top = door[2] + Z0 if w == door[1] else wz1; bot = Z0 if w == door[1] else wz0
        for sx in (-1, 1): P.box(tr, (c + sx * (w / 2 + 0.04), -D / 2 - 0.12, (top + bot) / 2), (0.1, 0.08, top - bot + 0.1), bevel=0.008, grain=2)
        P.box(tr, (c, -D / 2 - 0.12, top + 0.05), (w + 0.2, 0.08, 0.1), bevel=0.008, grain=0)
        if w != door[1]:
            P.box(tr, (c, -D / 2 - 0.16, bot - 0.04), (w + 0.26, 0.16, 0.06), bevel=0.008, grain=0)   # sill
            P.box(tr, (c, -D / 2 - 0.1, (top + bot) / 2), (0.04, 0.04, top - bot), grain=2); P.box(tr, (c, -D / 2 - 0.1, (top + bot) / 2), (w, 0.04, 0.04), grain=0)   # muntins
            for sx in (-1, 1):   # open shutters, slightly angled
                M_ = Matrix.Translation((c + sx * (w / 2 + 0.1), -D / 2 - 0.2, (top + bot) / 2)) @ Matrix.Rotation(sx * -0.5, 4, "Z")
                for j in range(3): P.box(wd, (sx * (0.09 + j * 0.17), 0, 0), (0.16, 0.04, top - bot), M=M_, bevel=0.005, grain=2, jitter=0.004, seed=80 + j)
                P.box(wd, (sx * 0.26, -0.03, 0), (0.5, 0.03, 0.09), M=M_, bevel=0.004, grain=0)
    gl = bmesh.new()
    for (c, w) in wins: _box(gl, (c, -D / 2 + 0.02, (wz0 + wz1) / 2), (w, 0.04, wz1 - wz0))
    if night: gm = P.solid_mat("cabin_lamplit", "#ffb860", rough=0.4, emit="#ffa040", estr=6.0)
    else:
        gm = bpy.data.materials.get("farm_window") or bpy.data.materials.new("farm_window"); gm.use_nodes = True
        b_ = gm.node_tree.nodes["Principled BSDF"]; b_.inputs["Base Color"].default_value = TC.lin("#2a3a48"); b_.inputs["Roughness"].default_value = 0.1; b_.inputs["Coat Weight"].default_value = 1.0
    _obj(name + "_glass", gl, [gm], root, ink=0)
    cu = P.MB()   # curtains behind the glass, tied back
    for (c, w) in wins:
        for sx in (-1, 1): P.box(cu, (c + sx * w * 0.33, -D / 2 + 0.12, (wz0 + wz1) / 2), (w * 0.26, 0.03, wz1 - wz0 - 0.05))
    # life around it
    for j in range(4):   # firewood stacked under the side eave (rows of split logs, end grain out)
        for k in range(9 - j):
            yy = -D / 2 + 0.6 + k * 0.42 + j * 0.21
            P.tube(lg, (-W / 2 - 0.85, yy, 0.18 + j * 0.3), (-W / 2 - 0.25, yy, 0.18 + j * 0.3), 0.15 * rng.uniform(0.85, 1.1), segs=7, mi=0, mi_cap=1, rot=rng.uniform(0, 6))
    P.tube(lg, (2.6, py0 - 1.6, 0.0), (2.6, py0 - 1.6, 0.55), 0.3, segs=14, mi=0, mi_cap=1)   # chopping stump + axe
    P.tube(wd, Vector((2.55, py0 - 1.55, 0.55)), Vector((2.25, py0 - 1.25, 1.2)), 0.025, segs=6)
    P.box(ir, (2.58, py0 - 1.58, 0.58), (0.06, 0.22, 0.14), M=None, bevel=0.01)
    for j in range(5): P.tube(lg, (3.0 + j * 0.12, py0 - 1.9 + j * 0.07, 0.07), (3.3 + j * 0.1, py0 - 1.4 + j * 0.05, 0.07), 0.07, segs=6, mi=0, mi_cap=1)
    P.box(wd, (-2.6, -D / 2 - 0.45, 0.62), (1.6, 0.36, 0.06), bevel=0.01, grain=0)   # porch bench
    for sx in (-1, 1): P.box(wd, (-2.6 + sx * 0.65, -D / 2 - 0.45, 0.5), (0.08, 0.32, 0.24), bevel=0.006, grain=2)
    for (bx, by) in ((W / 2 - 0.6, -D / 2 - 0.5), (W / 2 - 1.25, -D / 2 - 0.4)):   # barrels on the porch
        P.lathe(wd, [(0.0, 0.4), (0.27, 0.4), (0.33, 0.8), (0.27, 1.22), (0.0, 1.22)], 18, M=Matrix.Translation((bx, by, 0)))
        for zz in (0.5, 0.8, 1.1): P.lathe(ir, [(0.29 if zz != 0.8 else 0.34, zz - 0.025), (0.3 if zz != 0.8 else 0.345, zz - 0.025), (0.3 if zz != 0.8 else 0.345, zz + 0.025), (0.29 if zz != 0.8 else 0.34, zz + 0.025)], 18, M=Matrix.Translation((bx, by, 0)))
    P.lathe(ir, [(0.0, 0.02), (0.42, 0.02), (0.5, 0.36), (0.47, 0.36), (0.4, 0.06), (0.0, 0.06)], 20, M=Matrix.Translation((-W / 2 - 1.2, -D / 2 - 1.2, 0)))   # wash tub
    hs = [(door[0] + 0.13 * math.cos(a), -D / 2 - 0.16, 2.72 + 0.13 * math.sin(a)) for a in [math.radians(t) for t in range(-60, 241, 15)]]
    P.sweep(ir, hs, 0.018, segs=6)   # horseshoe over the door (open end up)
    lb = Vector((-1.4, py0 + 0.15, 2.7))   # lantern on the porch beam
    P.tube(ir, lb, lb + Vector((0, 0, -0.3)), 0.01, segs=5); P.lathe(ir, [(0.0, -0.62), (0.11, -0.62), (0.11, -0.58), (0.0, -0.58)], 10, M=Matrix.Translation(lb))
    lmp = P.MB(); P.lathe(lmp, [(0.0, -0.58), (0.08, -0.56), (0.09, -0.42), (0.05, -0.34), (0.0, -0.33)], 12, M=Matrix.Translation(lb))
    o1 = lg.build(name + "_logs", [P.M_wood("cabin_log", "#7a5a40", tex="rough_wood", size=0.7, contrast=0.95, mottle=0.5), P.endgrain_mat("cabin_end")], root, sharp=40)
    o2 = ck.build(name + "_chink", [_m("cabin_chink", "white_plaster_rough_01", "#b8ab94", 0.8, contrast=0.6)], root, sharp=40)
    o3 = st.build(name + "_stone", [P.tex_mat("barn_stone", os.path.join(P.ASSETS, "stone_01", "textures", "stone_01_diff_1k.jpg"), "#8a8274", contrast=0.6, size=0.35, proj="BOX", rough=0.85, bump=0.35, mottle=0.4)], root, sharp=60)
    o4 = wd.build(name + "_wood", [P.M_wood("cabin_wood", "#6e5440", tex="weathered_planks", size=0.8, contrast=0.85, mottle=0.4)], root, sharp=40)
    o5 = tr.build(name + "_trim", [P.M_wood("cabin_trim", "#5a4434", tex="weathered_planks", size=0.8, contrast=0.85, mottle=0.4)], root, sharp=40)
    o6 = ir.build(name + "_iron", [P.iron_mat("cabin_iron", rust_amt=0.5)], root, sharp=30)
    o7 = cu.build(name + "_curtain", [P.solid_mat("cabin_curtain", "#c8b088" if not night else "#ffcc88", rough=0.9, emit=("#ffb060" if night else None), estr=(1.5 if night else 0.0))], root, sharp=30)
    o8 = lmp.build(name + "_lamp", [P.solid_mat("cabin_lamp", "#ffd890", rough=0.3, emit="#ffb050", estr=(12.0 if night else 1.5))], root, sharp=30)
    for o in (o1, o4, o5): TC.add_ink(o, 0.02)
    for o in (o3, o6): TC.add_ink(o, 0.012)
    if night:
        ld = bpy.data.lights.new(name + "_lamp", "POINT"); ld.energy = 120; ld.color = (1.0, 0.7, 0.4); ld.shadow_soft_size = 0.15
        lo = bpy.data.objects.new(name + "_lamp_l", ld); bpy.context.scene.collection.objects.link(lo); lo.parent = root; lo.location = lb + Vector((0, -0.1, -0.5))
    return root


# ------------------------------------------------------------------ windmill
def windmill(loc, rot_z=0.0, s=1.0, H=10.0, blades=18, seed=2, name="windmill", spin=0.0):
    root = _root(name, loc, rot_z, s)
    iron = P.iron_mat("farm_wm_iron", color="#6a6a70", rust_amt=0.25)
    bm = bmesh.new()
    base, top = 1.6, 0.35
    legs = [Vector((sx * base, sy * base, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    tops = [Vector((sx * top, sy * top, H)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    def strut(a, b, r=0.05):
        d = b - a; L_ = d.length; q = d.to_track_quat("Z", "Y")
        _box(bm, (0, 0, 0), (r * 2, r * 2, L_), Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4())
    for i in range(4):
        strut(legs[i], tops[i], 0.07)
    for k in range(1, 6):
        t0 = (k - 1) / 5; t1 = k / 5
        for i in range(4):
            j = (i + 1) % 4
            a0 = legs[i].lerp(tops[i], t0); b0 = legs[j].lerp(tops[j], t0); a1 = legs[i].lerp(tops[i], t1); b1 = legs[j].lerp(tops[j], t1)
            strut(a1, b1, 0.035); strut(a0, b1, 0.025)
    _box(bm, (0, 0, H + 0.1), (1.0, 1.0, 0.12))
    _obj(name + "_tower", bm, [iron], root, ink=0.02)
    # head: hub, blades on a ring, tail vane
    hub = P._root(name + "_hub", (0, -0.7, H + 0.7), parent=root); hub.rotation_euler = (0, spin, 0)
    bm = bmesh.new(); R0, R1 = 0.55, 2.2
    for k in range(blades):
        a = 2 * math.pi * k / blades
        M = Matrix.Rotation(a, 4, "Y") @ Matrix.Rotation(0.35, 4, "Z")
        _box(bm, ((R0 + R1) / 2, 0, 0), (R1 - R0, 0.02, 0.3), M)
    for rr in (R0, R1 * 0.82):
        for k in range(36):
            a = 2 * math.pi * k / 36; _box(bm, (0, 0, 0), (2 * math.pi * rr / 36 + 0.02, 0.06, 0.06), Matrix.Rotation(a, 4, "Y") @ Matrix.Translation((0, 0, rr)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    _box(bm, (0, 0, 0), (0.35, 0.4, 0.35))
    _obj(name + "_wheel", bm, [_m("wm_blade", "rusty_metal_04", "#c8c4b8", 1.0, rough=0.5, contrast=0.4, metal=0.4)], hub, ink=0.015)
    bm = bmesh.new(); _box(bm, (0, 1.2, H + 0.7), (0.08, 2.4, 0.08)); _box(bm, (0, 2.6, H + 0.8), (0.03, 1.2, 0.9))
    _obj(name + "_tail", bm, [_m("wm_tail", "rusty_metal_04", "#b84a3a", 1.0, rough=0.5, contrast=0.5, metal=0.3)], root, ink=0.015)
    return root


# ------------------------------------------------------------------ water tower
def water_tower(loc, rot_z=0.0, s=1.0, H=7.0, R=2.0, name="wtower"):
    """r3b (user 2026-11-29: "the water tower doesn't have a lot of detail"): a proper ranch tank tower - a tank of
    individual weathered staves held by iron hoops with lug bolts, a shingled cone roof with a hatch and a finial, a plank
    walkway with a railing round the base of the tank, battered legs with X-braces and girts on stone footings, a ladder
    up one leg, and a swinging iron spout with its counterweight chain"""
    root = _root(name, loc, rot_z, s); rng = random.Random(sum(map(ord, name)))
    st, ir, wd, rf, stn = P.MB(), P.MB(), P.MB(), P.MB(), P.MB()
    n_st = 44
    for k in range(n_st):   # tank staves (slightly uneven: each its own width/lean/shade)
        a = 2 * math.pi * k / n_st; w_ = 2 * math.pi * R / n_st - 0.012
        M = Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((R - 0.04, 0, H + 1.62))
        P.box(st, (0, 0, 0), (0.08, w_, 3.24 + rng.uniform(-0.03, 0.05)), M=M, bevel=0.01, grain=2, jitter=0.006, seed=k)
    P.lathe(st, [(0.0, H - 0.02), (R - 0.02, H - 0.02), (R - 0.02, H + 0.06), (0.0, H + 0.06)], 40)   # tank floor
    for z in (H + 0.3, H + 0.95, H + 1.6, H + 2.25, H + 2.9):   # hoops + lug bolts
        P.lathe(ir, [(R + 0.01, z - 0.04), (R + 0.035, z - 0.04), (R + 0.035, z + 0.04), (R + 0.01, z + 0.04)], 44)
        a = rng.uniform(0, 6.28)
        P.box(ir, (0, 0, 0), (0.09, 0.16, 0.11), M=Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((R + 0.06, 0, z)), bevel=0.01)
    prof = [(0.0, H + 3.15), (R + 0.32, H + 3.15)]   # shingled cone roof: little steps down its slope
    for k in range(9):
        t0, t1 = k / 9.0, (k + 1) / 9.0
        r0 = (R + 0.32) * (1 - t0); r1 = (R + 0.32) * (1 - t1)
        prof += [(r0 + 0.03, H + 3.25 + 1.4 * t0 - 0.03), (r1 + 0.03, H + 3.25 + 1.4 * t1 - 0.06)]
    prof += [(0.0, H + 4.68)]
    P.lathe(rf, prof, 40)
    P.lathe(ir, [(0.0, H + 4.6), (0.05, H + 4.62), (0.05, H + 4.85), (0.13, H + 4.92), (0.1, H + 5.08), (0.0, H + 5.12)], 16)   # finial
    P.box(rf, (R * 0.45, 0, H + 3.9), (0.7, 0.6, 0.1), M=None, bevel=0.01)   # roof hatch (rough, it sits on the slope)
    # walkway: radial planks round the base of the tank + railing
    for k in range(64):
        a = 2 * math.pi * k / 64
        P.box(wd, (0, 0, 0), (0.95, 0.19, 0.06), M=Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((R + 0.38, 0, H - 0.1)), bevel=0.008, grain=1, jitter=0.01, seed=k)
    for k in range(16):
        a = 2 * math.pi * k / 16; c, s_ = math.cos(a), math.sin(a)
        P.box(wd, (c * (R + 0.8), s_ * (R + 0.8), H + 0.38), (0.07, 0.07, 0.96), bevel=0.008)
    for zz in (H + 0.48, H + 0.84):
        P.sweep(wd, [(math.cos(2 * math.pi * k / 48) * (R + 0.8), math.sin(2 * math.pi * k / 48) * (R + 0.8), zz) for k in range(48)], 0.03, segs=6, closed=True)
    # legs (battered), girts, X-braces, tie rods, footings
    top_r, bot_r = R * 0.7, R * 0.95; legs = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        b = Vector((sx * bot_r, sy * bot_r, 0.0)); t = Vector((sx * top_r, sy * top_r, H - 0.13)); legs.append((b, t))
        P.tube(wd, b, t, 0.16, segs=8)
        P.box(stn, (b.x, b.y, 0.12), (0.6, 0.6, 0.34), bevel=0.06, bsegs=2, jitter=0.03, seed=int(sx * 3 + sy))
    for k in range(4):
        (b0, t0), (b1, t1) = legs[k], legs[(k + 1) % 4]
        for (z0, z1) in ((0.6, H * 0.48), (H * 0.48, H - 0.35)):
            pa0 = b0.lerp(t0, z0 / (H - 0.13)); pa1 = b0.lerp(t0, z1 / (H - 0.13)); pb0 = b1.lerp(t1, z0 / (H - 0.13)); pb1 = b1.lerp(t1, z1 / (H - 0.13))
            P.tube(wd, pa0, pb1, 0.07, segs=6); P.tube(ir, pb0, pa1, 0.02, segs=6)   # a timber brace one way, an iron tie rod the other
            P.tube(wd, pa1, pb1, 0.08, segs=6)                                         # girt
    # ladder up the +x side to the walkway
    lb0 = Vector((bot_r + 0.75, -0.3, 0.0)); lt0 = Vector((R + 0.85, -0.3, H + 0.9))
    for dy in (0.0, 0.5): P.tube(wd, lb0 + Vector((0, dy, 0)), lt0 + Vector((0, dy, 0)), 0.035, segs=6)
    for k in range(1, 26):
        q = lb0.lerp(lt0, k / 26.0); P.tube(wd, q, q + Vector((0, 0.5, 0)), 0.02, segs=5)
    # the spout: an iron pipe swung up against the tank, with its counterweight chain up to the roof edge
    sp0 = Vector((-R * 0.72, R * 0.72, H + 0.35)); sp1 = Vector((-R * 1.45, R * 1.45, H - 0.9))
    P.tube(ir, sp0, sp1, 0.13, segs=12); P.tube(ir, sp1, sp1 + Vector((-0.12, 0.12, -0.35)), 0.15, segs=12)
    ch = [sp1.lerp(Vector((-R * 0.85, R * 0.85, H + 3.3)), k / 30.0) + Vector((0, 0, -0.3 * math.sin(math.pi * k / 30.0))) for k in range(31)]
    P.sweep(ir, ch, 0.015, segs=5, caps=True)
    P.box(ir, (-R * 1.2, R * 1.2, H + 0.6), (0.18, 0.18, 0.4), bevel=0.02)   # counterweight
    o1 = st.build(name + "_tank", [P.M_wood("wt_stave", "#8a6a4a", tex="weathered_planks", size=1.0, contrast=0.9, mottle=0.5)], root, sharp=30)
    o2 = rf.build(name + "_roof", [_m("wt_roof", "rusty_metal_04", "#5a4a44", 1.4, rough=0.6, contrast=0.8, metal=0.2)], root, sharp=30)
    o3 = wd.build(name + "_frame", [_m("wt_legs", "weathered_planks", "#6a5038", 1.0, contrast=0.8)], root, sharp=30)
    o4 = ir.build(name + "_iron", [P.iron_mat("farm_hoop", color="#2a2826", rust_amt=0.45)], root, sharp=30)
    o5 = stn.build(name + "_feet", [P.tex_mat("barn_stone", os.path.join(P.ASSETS, "stone_01", "textures", "stone_01_diff_1k.jpg"), "#8a8274", contrast=0.6, size=0.35, proj="BOX", rough=0.85, bump=0.35, mottle=0.4)], root, sharp=60)
    for o in (o1, o2, o3): TC.add_ink(o, 0.02)
    return root


# ------------------------------------------------------------------ silo
def silo(loc, rot_z=0.0, s=1.0, H=11.0, R=2.2, name="silo"):
    root = _root(name, loc, rot_z, s); mb = P.MB()
    prof = [(0, 0), (R, 0), (R, H)] + [(R * math.cos(t * math.pi / 2), H + R * 0.8 * math.sin(t * math.pi / 2)) for t in (0.25, 0.5, 0.75, 0.92)] + [(0, H + R * 0.8)]
    P.lathe(mb, prof, 40)
    o = mb.build(name + "_body", [P.tex_mat("farm_silo", "rusty_metal_04", "#b8bcc0", proj="BOX", size=2.0, rough=0.45, metal=0.5, contrast=0.5, seams=(0.9, 2, 0.5))], root, sharp=0); TC.add_ink(o, 0.035)
    return root


def hay(loc, rot_z=0.0, s=1.0, layers=(3, 2, 1), seed=3):
    return P.bale_stack(loc, rot_z, radius=0.32 * s, length=1.2 * s, layers=layers, seed=seed)
