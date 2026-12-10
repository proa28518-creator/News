"""Tongue re-pose at render time v2 (2026-12-04, user on opening v9: "his tongue is still sticking out of his mouth weird" /
"keep the cow's mouth contained"; earlier tip: "keep it in his mouth, angle it up ... then just change the angle").
Probe: the rig's tongue pivot sits UNDER the muzzle (8-22 cm below its front, ~10 cm back), so every aim hung the tongue out
from under the chin. Run by shot_render.py --extra AFTER the shot's own extras. For the hero lickers only (env TU_ONLY,
comma list of cow seeds), every frame the tongue is visible:
 - its root moves to the lip line, just inside the FRONT of the muzzle (found on the evaluated body mesh each frame);
 - it points forward along the cow's heading, tilted UP by an angle that sweeps EL0 -> EL1 over each stroke (one lick =
   the angle changing), a small alternating side swing;
 - its length is IN (inside the muzzle) + VIS (showing), eased out over the stroke's first 2 frames and back in over its
   last 2 (the strokes = the baked runs of visible frames).
Env TU_SET (json) overrides TU; TU_MODE=probe prints numbers."""
import bpy, math, os, json
from mathutils import Vector, Matrix, Euler
TU = dict(EL0=0.20, EL1=0.65, YAW=0.05, VIS=0.115, IN=0.05, BACK=0.05, UP=0.035, TBW=1.0, TBT=1.2, PER=0, MOUTH=1, MX=0.04, MY=0.05, MZ=0.03, MIN=0.012, OFF=0.035, JAW=0.28, HINGE=0.45, LIP=0.40, BAND=0.8)
TU.update(json.loads(os.environ.get("TU_SET", "{}")))
_probe = os.environ.get("TU_MODE") == "probe"
_only = [s for s in os.environ.get("TU_ONLY", "").split(",") if s]
_P = []
for _p in [o for o in bpy.data.objects if o.name.endswith("_tpiv")]:
    _seed = _p.name[3:].split("_")[0]
    if _only and _seed not in _only: continue
    _tg = next((c for c in _p.children if c.type == "MESH" and c.name.endswith("_tongue")), None)
    if _tg is None or "r0" not in _p: continue
    _arm = _p.parent
    _body = [c for c in _arm.children if c.type == "MESH" and not any(s in c.name for s in ("tongue", "mouth", "_ink", "eye", "horn", "lid", "iris", "glint"))]
    bpy.context.view_layer.update()
    _L = _p.matrix_world.inverted() @ _tg.matrix_world
    _VL = [_L @ v.co for v in _tg.data.vertices]
    _tip = max(_VL, key=lambda q: q.length)
    # the tongue's own frame in pivot space (toon_cow builds it along D, curling its tip toward Nn): root, middle, curl
    _ax0 = (_tip - sum(_VL, Vector()) / len(_VL)).normalized()
    _pr = sorted(_VL, key=lambda q: q.dot(_ax0)); _n = len(_pr)
    _root = sum(_pr[:max(1, _n // 10)], Vector()) / max(1, _n // 10)
    _lo, _hi = _pr[0].dot(_ax0), _pr[-1].dot(_ax0)
    _mid = [q for q in _pr if 0.45 <= (q.dot(_ax0) - _lo) / max(1e-9, _hi - _lo) <= 0.55]
    _midc = sum(_mid, Vector()) / max(1, len(_mid))
    _D = (_midc - _root).normalized(); _off = (_tip - _root); _Nn = (_off - _D * _off.dot(_D))
    _Nn = _Nn.normalized() if _Nn.length > 1e-6 else _D.orthogonal().normalized()
    # the strokes: runs of frames where the baked tongue is shown
    _vis = sorted(f for f, S in ST.frames.items() if f > 0 and _tg.name in S["obj"] and not S["obj"][_tg.name][3])
    _runs = []
    for f in _vis:
        if _runs and f == _runs[-1][1] + 1: _runs[-1][1] = f
        else: _runs.append([f, f])
    if TU["PER"]:   # one long shown run = several laps every PER frames (1a: 6 out, 1 back in the mouth)
        _r2 = []
        for a_, b_ in _runs:
            if b_ - a_ + 1 < 1.5 * TU["PER"]: _r2.append([a_, b_]); continue
            s_ = a_ + 1
            if a_ < s_: _r2.append([a_, a_])
            while s_ <= b_: _r2.append([s_, min(b_, s_ + int(TU["PER"]) - 1)]); s_ += int(TU["PER"])
        _runs = _r2
    if _p.animation_data: _p.animation_data_clear()   # its baked keys would be re-applied at render time over the new pose
    _P.append(dict(piv=_p, tg=_tg, tip=_tip, D=_D, Nn=_Nn, root=_root.copy(), midc=_midc.copy(), arm=_arm, body=_body, runs=_runs))
_MAT = bpy.data.materials.new("tu_mouth"); _MAT.use_nodes = True
_bs = _MAT.node_tree.nodes.get("Principled BSDF")
if _bs: _bs.inputs["Base Color"].default_value = (0.045, 0.006, 0.008, 1.0); _bs.inputs["Roughness"].default_value = 0.6
_INK = bpy.data.materials.new("tu_mouth_ink"); _INK.use_nodes = True
_bi = _INK.node_tree.nodes.get("Principled BSDF")
if _bi: _bi.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0); _bi.inputs["Roughness"].default_value = 1.0
def _card(nm, mat):
    import bmesh as _bm
    me_ = bpy.data.meshes.new(nm); b_ = _bm.new()
    # an open-mouth shape in profile: a rounded wedge, wide at the front (x = +1), narrowing to the corner (x = -1)
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40; x = math.cos(t); y = math.sin(t) * (0.55 + 0.45 * (x + 1) / 2)
        pts.append(b_.verts.new((x, y, 0.0)))
    b_.faces.new(pts); b_.to_mesh(me_); b_.free()
    o_ = bpy.data.objects.new(nm, me_); bpy.context.scene.collection.objects.link(o_); me_.materials.append(mat); o_.hide_render = True
    return o_
for d in _P:
    d["mo"] = _card(d["piv"].name + "_tumouth", _MAT); d["mi"] = _card(d["piv"].name + "_tumouth_ink", _INK)
print("TONGUE-UP v2: %s TU %s" % ([(d["piv"].name, d["runs"]) for d in _P], TU), flush=True)

# ---- v3: a real open mouth. The rig has no jaw: a shape key drops the lower front of the muzzle (below the lip line,
# in front of a hinge) by JAW radians; the faces that straddle the lip line stretch into the gap and take a dark mouth
# material while it is open, so the tongue lies on the lower jaw and comes straight out between the lips.
from mathutils import Matrix as _Mx
_MAT_IN = bpy.data.materials.new("tu_mouth_in"); _MAT_IN.use_nodes = True
_bsi = _MAT_IN.node_tree.nodes.get("Principled BSDF")
if _bsi: _bsi.inputs["Base Color"].default_value = (0.05, 0.008, 0.01, 1.0); _bsi.inputs["Roughness"].default_value = 0.7
for d in _P:
    arm = d["arm"]; bd = arm.data.bones
    hb = bd["Head"]; tb = bd["Tail1"]
    Za = (arm.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))).normalized()   # world up, in armature space
    Fa = hb.tail_local - tb.head_local; Fa = (Fa - Za * Fa.dot(Za)).normalized(); Sa = Fa.cross(Za).normalized()
    d["jaw"] = []
    for b in d["body"]:
        if b.data.users > 1: b.data = b.data.copy()
        me = b.data; T = arm.matrix_world.inverted() @ b.matrix_world; Ti = T.inverted()
        gi = b.vertex_groups.get("Head")
        if gi is None: continue
        hv = []
        for v in me.vertices:
            w = next((g.weight for g in v.groups if g.group == gi.index), 0.0)
            if w > 0.6: hv.append((v.index, T @ v.co))
        if not hv: continue
        fs = [p.dot(Fa) for _, p in hv]; fmax, fmin = max(fs), min(fs); Lh = fmax - fmin
        fr = [(i, p) for i, p in hv if p.dot(Fa) > fmax - 0.25 * Lh]; zlo = min(p.dot(Za) for _, p in fr); zhi = max(p.dot(Za) for _, p in fr)
        zt = zlo + TU["LIP"] * (zhi - zlo); fh = fmax - TU["HINGE"] * Lh
        hs = sorted(set(round(p.dot(Za), 4) for i, p in hv if p.dot(Fa) > fh))
        gaps = [((a + b) / 2, b - a) for a, b in zip(hs, hs[1:])]
        zl = max(gaps, key=lambda g: g[1] - 1.5 * abs(g[0] - zt))[0] if gaps else zt   # a clean gap between vertex rows
        # hinge point: on the head's centre plane
        cs = sum((p.dot(Sa) for _, p in hv)) / len(hv); H = Fa * fh + Sa * cs + Za * zl
        R = _Mx.Rotation(-TU["JAW"], 3, Sa)
        low = set()
        if me.shape_keys is None: b.shape_key_add(name="Basis", from_mix=False)
        sk = b.shape_key_add(name="tu_jaw", from_mix=False); sk.value = 0.0
        for i, p in hv:
            f_ = p.dot(Fa)
            if p.dot(Za) < zl and f_ > fh - 0.05 * Lh:
                t = max(0.0, min(1.0, (f_ - (fh - 0.05 * Lh)) / (0.2 * Lh))); t = t * t * (3 - 2 * t)
                q = H + (R @ (p - H) - (p - H)) * t + (p - H)
                sk.data[i].co = Ti @ q; low.add(i)
        tw = {}
        for i, p in hv:
            f_ = p.dot(Fa); t = max(0.0, min(1.0, (f_ - (fh - 0.05 * Lh)) / (0.2 * Lh))); tw[i] = t * t * (3 - 2 * t)
        band = [pl.index for pl in me.polygons if any(vi in low for vi in pl.vertices) and not all(vi in low for vi in pl.vertices)
                and max(tw.get(vi, 0.0) for vi in pl.vertices if vi in low) > 0.3]
        below = [p.dot(Za) for i, p in hv if p.dot(Fa) > fh and p.dot(Za) < zl]; above = [p.dot(Za) for i, p in hv if p.dot(Fa) > fh and p.dot(Za) > zl]
        ga = max(below) if below else zl - 0.01; gb = min(above) if above else zl + 0.01; hg = max(1e-4, (gb - ga) / 2)
        ah = me.attributes.new("tu_h", "FLOAT", "POINT"); at = me.attributes.new("tu_t", "FLOAT", "POINT")
        hd_ = {i: p for i, p in hv}
        for v in me.vertices:
            p = T @ v.co; ah.data[v.index].value = (p.dot(Za) - zl) / hg; at.data[v.index].value = tw.get(v.index, 0.0) if v.index in hd_ else 0.0
        opens = []
        for si, m in enumerate(me.materials):
            if m is None or not m.use_nodes: continue
            mc = m.copy(); me.materials[si] = mc; nt = mc.node_tree; N = nt.nodes; Lk = nt.links
            outn = next((n for n in N if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next((n for n in N if n.type == "OUTPUT_MATERIAL"), None)
            if outn is None or not outn.inputs["Surface"].is_linked: continue
            src = outn.inputs["Surface"].links[0].from_socket
            a1 = N.new("ShaderNodeAttribute"); a1.attribute_name = "tu_h"; a2 = N.new("ShaderNodeAttribute"); a2.attribute_name = "tu_t"
            ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; Lk.new(a1.outputs["Fac"], ab.inputs[0])
            lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; Lk.new(ab.outputs[0], lt.inputs[0]); lt.inputs[1].default_value = TU["BAND"]
            gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; Lk.new(a2.outputs["Fac"], gt.inputs[0]); gt.inputs[1].default_value = 0.25
            m1_ = N.new("ShaderNodeMath"); m1_.operation = "MULTIPLY"; Lk.new(lt.outputs[0], m1_.inputs[0]); Lk.new(gt.outputs[0], m1_.inputs[1])
            ov = N.new("ShaderNodeValue"); ov.outputs[0].default_value = 0.0
            m2_ = N.new("ShaderNodeMath"); m2_.operation = "MULTIPLY"; Lk.new(m1_.outputs[0], m2_.inputs[0]); Lk.new(ov.outputs[0], m2_.inputs[1])
            dk = N.new("ShaderNodeBsdfPrincipled"); dk.inputs["Base Color"].default_value = (0.05, 0.008, 0.01, 1.0); dk.inputs["Roughness"].default_value = 0.7
            mx = N.new("ShaderNodeMixShader"); Lk.new(m2_.outputs[0], mx.inputs[0]); Lk.new(src, mx.inputs[1]); Lk.new(dk.outputs[0], mx.inputs[2])
            Lk.new(mx.outputs[0], outn.inputs["Surface"]); opens.append(ov)
        d["jaw"].append(dict(ob=b, sk=sk, band=[], orig={}, mi=0, opens=opens, H=H, front=Fa * fmax + Sa * cs + Za * zl, zl=zl))
        # the ink hull follows the same jaw (same topology copy)
        ink = bpy.data.objects.get(b.name + "_ink")
        if ink is not None and len(ink.data.vertices) == len(me.vertices):
            if ink.data.users > 1: ink.data = ink.data.copy()
            Tk = arm.matrix_world.inverted() @ ink.matrix_world; Tki = Tk.inverted()
            if ink.data.shape_keys is None: ink.shape_key_add(name="Basis", from_mix=False)
            sk2 = ink.shape_key_add(name="tu_jaw", from_mix=False); sk2.value = 0.0
            for i in low:
                p = Tk @ ink.data.vertices[i].co; f_ = p.dot(Fa)
                t = max(0.0, min(1.0, (f_ - (fh - 0.05 * Lh)) / (0.2 * Lh))); t = t * t * (3 - 2 * t)
                sk2.data[i].co = Tki @ (H + (R @ (p - H) - (p - H)) * t + (p - H))
            d["jaw"][-1]["sk2"] = sk2
        print("TONGUE-UP jaw %s: %d head verts, %d jaw verts, %d lip faces, hinge %.2f of head" % (b.name, len(hv), len(low), len(band), TU["HINGE"]), flush=True)


def _jaw_set(d, k):
    for j in d.get("jaw", []):
        j["sk"].value = k
        if "sk2" in j: j["sk2"].value = k
        for ov in j.get("opens", []): ov.outputs[0].default_value = 1.0 if k > 0.05 else 0.0


def _head_pt(d, p_arm):
    arm = d["arm"]; pb = arm.pose.bones["Head"]
    return arm.matrix_world @ (pb.matrix @ (pb.bone.matrix_local.inverted() @ p_arm))


def _ss(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def _repose(ff):
    f = int(round(ff))
    for d in _P:
        piv, tg, tipL = d["piv"], d["tg"], d["tip"]
        run = next(((i, r) for i, r in enumerate(d["runs"]) if r[0] <= f <= r[1]), None)
        if run is None or tg.hide_render:
            d["mo"].hide_render = True; d["mi"].hide_render = True; _jaw_set(d, 0.0); continue
        i_run, (fa, fb) = run
        bpy.context.view_layer.update()
        arm = d["arm"]; pb = arm.pose.bones
        hd = arm.matrix_world @ pb["Head"].tail; tl = arm.matrix_world @ pb["Tail1"].head
        F = Vector((hd.x - tl.x, hd.y - tl.y, 0)).normalized(); Z = Vector((0, 0, 1)); X = F.cross(Z).normalized()
        pv = piv.matrix_world.translation.copy()
        # the muzzle front and the lip line on the evaluated body mesh
        dg = bpy.context.evaluated_depsgraph_get(); best = None
        for b in d["body"]:
            oe = b.evaluated_get(dg); me = oe.to_mesh(); mw = b.matrix_world
            V = [mw @ v.co for v in me.vertices]; oe.to_mesh_clear()
            near = [v for v in V if (v - pv).length < 0.45]
            if not near: continue
            M = max(near, key=lambda v: (v - pv).dot(F))
            front = [v for v in near if (v - pv).dot(F) > (M - pv).dot(F) - 0.05]
            zlo = min((v - pv).dot(Z) for v in front)
            best = (M, zlo)
        if best is None: continue
        M, zlo = best
        R0 = pv + F * ((M - pv).dot(F) - TU["BACK"]) + Z * (zlo + TU["UP"])
        # the stroke: angle sweeps up, length eases out / in
        n = max(1, fb - fa); u = (f - fa) / n
        el = TU["EL0"] + (TU["EL1"] - TU["EL0"]) * _ss(u)
        yaw = TU["YAW"] * (1 if i_run % 2 == 0 else -1) * math.sin(math.pi * u)
        dw = (F * (math.cos(el) * math.cos(yaw)) + X * (math.cos(el) * math.sin(yaw)) + Z * math.sin(el)).normalized()
        kout = 1.0
        if f - fa < 3: kout = (0.35, 0.65, 0.88)[f - fa]          # v5 (user: "less aggressive"): eases out / back over 3 frames
        if fb - f < 3: kout = min(kout, (0.3, 0.6, 0.85)[fb - f])
        JW = bool(d.get("jaw"))
        if JW:   # v3: the jaw drops open, the tongue lies on it and comes straight out between the lips
            _jaw_set(d, kout); bpy.context.view_layer.update()
            j = d["jaw"][0]; Hw = _head_pt(d, j["H"]); Fw_ = _head_pt(d, j["front"]) - Hw; INw = Fw_.length; Fw = Fw_.normalized()
            Zp = (Z - Fw * Z.dot(Fw)).normalized(); Xp = Fw.cross(Zp)
            a_ = -0.5 * TU["JAW"] * kout + el
            dw = (Fw * (math.cos(a_) * math.cos(yaw)) + Xp * (math.cos(a_) * math.sin(yaw)) + Zp * math.sin(a_)).normalized()
            R0 = Hw + Fw * (0.12 * INw)
        r0 = Euler(piv["r0"]); s0 = Vector(piv["s0"])
        piv.rotation_euler = r0; piv.scale = s0.copy(); bpy.context.view_layer.update()
        m1 = piv.matrix_world.copy(); L0 = ((m1 @ tipL) - (m1 @ d["root"] if JW else m1.translation)).length
        Lw = ((0.88 * INw if JW else TU["IN"]) + TU["VIS"]) * kout; k = max(0.05, Lw / max(1e-6, L0))
        piv.scale = s0 * k; bpy.context.view_layer.update()
        m1 = piv.matrix_world.copy(); R1 = m1.to_3x3().normalized()
        D0 = (R1 @ d["D"]).normalized(); N0 = (R1 @ d["Nn"]); N0 = (N0 - D0 * N0.dot(D0)).normalized()
        Nw = Z - dw * Z.dot(dw); Nw = Nw.normalized() if Nw.length > 1e-4 else -F
        A0 = Matrix((D0, N0, D0.cross(N0))).transposed(); A1 = Matrix((dw, Nw, dw.cross(Nw))).transposed()
        Q = (A1 @ A0.inverted()).to_quaternion()
        loc_, rot_, sc_ = m1.decompose()
        piv.matrix_world = Matrix.LocRotScale(R0, Q @ rot_, sc_); bpy.context.view_layer.update()
        if JW:   # the tongue's root (not the rig pivot, which sits on its edge) goes to the hinge point
            sh = R0 - piv.matrix_world @ d["root"]; mwp = piv.matrix_world.copy(); mwp.translation = mwp.translation + sh
            piv.matrix_world = mwp; bpy.context.view_layer.update()
        mo = d["mo"]; mi = d["mi"]; mo.hide_render = mi.hide_render = not TU["MOUTH"]
        Fm = Vector((dw.x, dw.y, 0)).normalized()
        C = bpy.context.scene.camera.matrix_world.translation
        rw = piv.matrix_world @ d["root"]; mw_ = piv.matrix_world @ d["midc"]; ax = (mw_ - rw).normalized()
        E = rw + ax * (((M - rw).dot(F)) / max(0.3, ax.dot(F)))   # where the tongue's centre line crosses the muzzle front
        Pm = E - F * TU["MIN"]                                    # the mouth centre: on the tongue line, a little behind the front
        hit = None
        for b in d["body"]:
            oe = b.evaluated_get(bpy.context.evaluated_depsgraph_get()); mi_ = b.matrix_world.inverted()
            ok, loc, nor, idx = oe.ray_cast(mi_ @ C, (mi_.to_3x3() @ (Pm - C)).normalized(), distance=(Pm - C).length * 1.5)
            if ok: hit = b.matrix_world @ loc
        Pc = (hit if hit is not None and (hit - C).length < (Pm - C).length else Pm)
        vz = (C - Pc).normalized(); vx = (Fm - vz * Fm.dot(vz)).normalized(); vy = vz.cross(vx)
        Rm = Matrix((vx, vy, vz)).transposed().to_quaternion()
        o_ = 1.0 - 0.35 * (1.0 - kout)
        mo.matrix_world = Matrix.LocRotScale(Pc + vz * TU["OFF"], Rm, Vector((TU["MX"], TU["MZ"] * o_, 1.0)))
        mi.matrix_world = Matrix.LocRotScale(Pc + vz * (TU["OFF"] - 0.003), Rm, Vector((TU["MX"] + 0.007, TU["MZ"] * o_ + 0.007, 1.0)))
        if _probe:
            print("TU mouth", mo.name, mo.hide_render, tuple(round(v, 3) for v in mo.matrix_world.translation), tuple(round(v, 3) for v in mo.matrix_world.to_scale()), "R0", tuple(round(v, 3) for v in R0), "M", tuple(round(v, 3) for v in M), flush=True)
            tw = piv.matrix_world @ tipL
            print("TU f%d %s run %d-%d u %.2f el %.2f len %.3f root-front %.3f tip %s" % (f, piv.name, fa, fb, u, el, Lw, (M - R0).dot(F),
                  tuple(round((tw - R0).dot(a), 3) for a in (F, X, Z))), flush=True)


import shotlib as _SLt
_A0t = _SLt.apply_at
def _ap_t(state, ff, *a_, **k_):
    r_ = _A0t(state, ff, *a_, **k_)
    _repose(ff)
    return r_
_SLt.apply_at = _ap_t
SL.apply_at = _ap_t
