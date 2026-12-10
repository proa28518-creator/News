"""Clip A 1a layer, acting v4 (2026-12-03) = clipA_1a_acting3.py (cam3 + acting_1a) plus the user's two notes on opening v7,
nothing else:
 1. "Tongues lick his hands" (f196-216): his hands come off his hips to hang at his sides, right under each mob cow's muzzle
    (arms in front of the coat, so they show), and each cow's tongue strokes its hand over and over - the tip aimed every frame
    at the hand as actually posed, 1.5 cm in front of the hand disc (contact, never through the hand or his card, which stay
    camera-parallel). The cows' old coat licks (tongues hanging in the air) are cleared; a small head dip rides each stroke and
    the hand lifts a little into each lick, so something moves every frame.
 2. "Smooth the pile's edge": every salt pile on the ground in this layer (the poured pile + the extra piles) is rebuilt with a
    soft foot - the same body, but the base rolls off smoothly into the dirt following the real ground (softplus), the
    outline wobble is calmed toward the rim and the fine lumps fade out there. No ink line. sets.py is not touched."""
import os
_D = r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
INJECT = []
_g = {}; exec(open(os.path.join(_D, "clipA_1a_acting3.py"), encoding="utf-8").read(), _g); INJECT += _g["INJECT"]

# ---------------------------------------------------------------------------------------------------------- 2. pile edges
_PILE_FN = '''
# r8 (user 2026-12-03: "Smooth the pile's edge"): same heap, a soft foot that meets the ground cleanly
def _smooth_salt8(o, r, h, seed, base, res=128):
    from mathutils import noise as _nz
    import bmesh as _bm
    O_ = o.location.copy(); sc_ = o.scale[0] if o.scale[0] > 1e-6 else 1.0
    S8, SINK8 = 0.05, 0.035   # r8 test 1: a 6 mm sink left a paper-thin skirt that broke into islands on the dirt bumps;
                              # now the foot is a rounded roll (~33 deg where it meets the ground) on the old footprint
    def _sst(a_, b_, x_):
        t_ = min(1.0, max(0.0, (x_ - a_) / (b_ - a_))); return t_ * t_ * (3 - 2 * t_)
    bm = _bm.new(); vs = []
    for j in range(res + 1):
        row = []
        for i in range(res + 1):
            u = -1 + 2 * i / res; v = -1 + 2 * j / res; x, y = u * r * 1.6, v * r * 1.6
            d0 = math.hypot(x, y) / r
            amp = 0.12 + (0.045 - 0.12) * _sst(0.7, 0.95, d0)          # full slumps in the body, a calm outline at the rim
            d = d0 * (1 + amp * _nz.noise(Vector((x * 0.9 + seed, y * 0.9, 1.0))))
            if d < 1: ho = h * (1 - d) ** 1.15 * (1 + 0.1 * _nz.noise(Vector((x * 2.5, y * 2.5 + seed, 2))))
            else: ho = -(d - 1) * h
            ho -= base                                                     # height over the ground (the old sheet sat base m deep)
            ho += 0.015 * (_nz.noise(Vector((x * 18, y * 18, seed))) + 0.5) * _sst(0.02, 0.1, ho)   # fine lumps, faded out at the foot
            hn = S8 * (math.log1p(math.exp(ho / S8)) if ho < 20 * S8 else ho / S8) - SINK8   # softplus: rolls off smoothly into the dirt
            wx, wy = O_.x + x * sc_, O_.y + y * sc_
            row.append(bm.verts.new((x, y, ((gz(wx, wy) - O_.z) + hn) / sc_)))
        vs.append(row)
    for j in range(res):
        for i in range(res): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new(o.data.name + "_r8"); bm.to_mesh(me); bm.free(); me.shade_smooth()
    for m_ in o.data.materials: me.materials.append(m_)
    old = o.data; o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    print("r8: smoothed the foot of %s (r %.2f h %.2f)" % (o.name, r, h), flush=True)
_smooth_salt8(pile, RP, HP, 4, 0.08)
'''
INJECT += [
    ('pile.location.z -= 0.03   # skirt edge under the dirt\n', _PILE_FN, "after"),
    ('    if pile.data.materials and not xp.data.materials: xp.data.materials.append(pile.data.materials[0])\n',
     '    _smooth_salt8(xp, r, XH * (r / XR), 20 + k_, 0.05)\n', "after"),
]

# ---------------------------------------------------------------------------------------------- 1a. hands at his sides
_ARMS = '''
# r8 (user 2026-12-03: "Tongues lick his hands"): from f193 his hands leave his hips and hang at his sides, each right under
# the muzzle of the mob cow on that side (found on his card plane from the measured mouths), arms in front of the coat
_MOB8 = [t8 for t8 in _TP if t8[3] is not None and PILE_OF.get(t8[1].name) == -1]
LK8 = {"L": 198, "R": 200}; PER8 = 7          # first stroke per side, a stroke every 7 frames (6 frames out, 1 in the mouth)
SIDE8 = {}
for t8 in _MOB8:
    acc8 = Vector((0.0, 0.0)); n8 = 0
    for f8 in range(198, NE + 1, 3):
        sc.frame_set(f8); q8, X8, Y8, Z8 = he.frame_axes(f8); O8 = Vector(he.root_fn(f8))
        p8, k8 = he.to_plane(O8, X8, Y8, Z8, _MZ[id(t8[3])][f8]); acc8 += p8; n8 += 1
    pm8 = acc8 / max(1, n8); s8 = "L" if pm8.x < 0 else "R"
    SIDE8[s8] = (t8, pm8)
    print("r8: mob cow%d mouth on his card (%.2f, %.2f) u -> licks his %s hand" % (t8[2], pm8.x, pm8.y, s8), flush=True)
def _strokes8(s_):
    a_ = LK8[s_]; out_ = []
    while a_ <= NE - 2: out_.append((a_, a_ + 5)); a_ += PER8
    return out_
def _lift8(s_, f_):   # the hand rises a little into each lick, then settles
    for a_, b_ in _strokes8(s_):
        if a_ - 1 <= f_ <= b_ + 1: return 0.06 * math.sin(math.pi * (f_ - a_ + 1) / (b_ - a_ + 2))
    return 0.0
for ch8 in ("aLx", "aLy", "aRx", "aRy", "fL", "fR", "eL", "eR", "gL", "gR"):
    d8 = he.ch.get(ch8, {})
    for fk8 in [k_ for k_ in d8 if k_ > 192.5]: del d8[fk8]
K(193, **HIPS); K(196, fL=0, fR=0); K(197, fL=1, fR=1)
HT8 = {}
for s8, sg8 in (("L", -1), ("R", 1)):
    # (r8 test 1: under the muzzle the hand was out of arm's reach and hid behind the cow's nose) - beside his coat, just
    # inside the muzzle on screen, a little below the mouth
    if s8 in SIDE8: pm8 = SIDE8[s8][1]; hx8, hy8 = sg8 * 0.36, pm8.y + 0.05   # (tests 2-3: at his coat's edge the black hand merged into the coat outline, and lower was past arm's reach) - resting on the coat at his hip, black on olive
    else: hx8, hy8 = sg8 * 1.0, 1.75
    HT8[s8] = (hx8, hy8)
    print("r8: his %s hand at (%.2f, %.2f) u on his card" % (s8, hx8, hy8), flush=True)
for f8 in range(199, NE + 3):
    kw8 = {}
    for s8, sg8 in (("L", -1), ("R", 1)):
        hx8, hy8 = HT8[s8]
        kw8["a%sx" % s8] = hx8 + 0.025 * math.sin(2 * math.pi * f8 / 29.0 + (0.0 if s8 == "L" else 1.7))
        kw8["a%sy" % s8] = hy8 + _lift8(s8, f8) + 0.015 * math.sin(2 * math.pi * f8 / 23.0 + (0.6 if s8 == "L" else 2.2))
        kw8["e%s" % s8] = 1.0; kw8["f%s" % s8] = 1.0
    K(f8, **kw8)
'''
INJECT += [('for t_ in TOONS: t_.solve(FR)\n', _ARMS, "before")]

# ----------------------------------------------------------------------------------- 1b. the tongues stroke the hands
_LICK = '''
# r8: the mob cows' old coat licks (tongue hanging in the air) cleared; each tongue now strokes its hand, the tip on the hand
# as posed every frame (1.5 cm in front of the hand disc: contact, never through it or his card)
HW8 = {"L": {}, "R": {}}; HR8 = he.u * 0.14
for f8 in range(185, NE + 2):
    f8c = min(f8, NE); sc.frame_set(f8c); he.pose(f8c, None, 0.0); bpy.context.view_layer.update()
    for s8 in ("L", "R"): HW8[s8][f8] = he.hands[s8].location.copy()
    if f8 == 208:
        q_, X_, Y_, Z_ = he.frame_axes(f8)
        print("r8: f208 hands as posed on his card", [tuple(round(c_, 2) for c_ in he.to_plane(Vector(he.root_fn(f8)), X_, Y_, Z_, HW8[s_][f8])[0]) for s_ in ("L", "R")], flush=True)
def _hand_t8(s_, sg_, fa_, fb_):
    def tf(f_):
        f_ = int(min(max(f_, 185), NE + 1)); sc.frame_set(min(f_, NE)); q_, X_, Y_, Z_ = he.frame_axes(min(f_, NE))
        u_ = min(1.0, max(0.0, (f_ - fa_) / max(1, fb_ - fa_))); u_ = u_ * u_ * (3 - 2 * u_)
        H_ = HW8[s_][f_]; C_ = he.cam.matrix_world.translation
        # up the hand: from its lower outer edge to its upper inner edge (inside the disc the whole way)
        P_ = H_ + X_ * (sg_ * HR8 * 0.45 * (1 - 2 * u_)) + Y_ * (HR8 * (-0.65 + 1.3 * u_))
        return P_ + (C_ - P_).normalized() * 0.025
    return tf
# r4lib.aim_key never shortens a tongue below 0.25x (its rest tongue is long): the hand is nearer than that, so the tip
# overshot through it. Same aim, lower floor - for these strokes only (restored right after).
import inspect as _in8
_src8 = _in8.getsource(R4.aim_key).replace("kz = max(0.25, min(KZMAX, kz))", "kz = max(0.06, min(KZMAX, kz))")
assert "max(0.06," in _src8
_g8 = dict(R4.__dict__); exec(_src8, _g8); _AIMK8 = _g8["aim_key"]; _AIMK0 = R4.aim_key
for s8, sg8 in (("L", -1), ("R", 1)):
    if s8 not in SIDE8: continue
    (ag8, arm8, sd8, tp8), pm8 = SIDE8[s8]
    tg8 = bpy.data.objects.get("cow%d_tongue" % sd8); m8 = bpy.data.objects.get("cow%d_mouth" % sd8)
    shw8 = [tg8] + ([m8] if m8 else []) + list(tg8.children)
    from mathutils import Euler as _Eu8
    tp8.animation_data_clear(); tp8.rotation_euler = _Eu8(tp8["r0"]); tp8.scale = Vector(tp8["s0"])
    for o8 in shw8:
        o8.animation_data_clear(); o8.hide_render = True; o8.keyframe_insert("hide_render", frame=1)
    # a small head dip with each stroke (the head bone carries the tongue pivot, so the aim below includes it)
    ctl8 = R4.head_ctl(arm8, sd8)
    def kh8(f_, p_):
        ctl8.location = (p_, 0.0, 0.0); ctl8.keyframe_insert("location", frame=f_)
    kh8(1, 0.0); kh8(LK8[s8] - 6, 0.0)
    for a8, b8 in _strokes8(s8):
        kh8(a8 - 1, -0.035); kh8(a8 + 3, 0.015)
    kh8(NE + 2, -0.01)
    ad8 = ctl8.animation_data
    for fc8 in (ad8.action.fcurves if ad8 and ad8.action and hasattr(ad8.action, "fcurves") else []):
        for kp8 in fc8.keyframe_points: kp8.interpolation = "BEZIER"
    bpy.context.view_layer.update()
    tip8 = R4.tongue_tip_rest(tp8, tg8)
    R4.aim_key = _AIMK8
    for a8, b8 in _strokes8(s8):
        sl8 = R4.aim_stroke(tp8, tg8, a8, min(b8, NE), _hand_t8(s8, sg8, a8, min(b8, NE)), tip=tip8)
        print("r8: cow%d licks his %s hand f%d-%d %s" % (sd8, s8, a8, min(b8, NE), sl8), flush=True)
    R4.aim_key = _AIMK0
    # check every frame: tip on the hand, and no tongue point behind his card plane or behind the hand disc
    worst8 = [9.0, 9.0, 0.0, None]
    for f8 in range(LK8[s8] - 1, NE + 1):
        sc.frame_set(f8); bpy.context.view_layer.update()
        if tg8.hide_render: continue
        q_, X_, Y_, Z_ = he.frame_axes(f8); C_ = he.cam.matrix_world.translation; Fw = -Z_
        O_ = Vector(he.root_fn(f8)); dpl = (O_ - C_).dot(Fw); H_ = HW8[s8][f8]; dh = (H_ - C_).dot(Fw)
        W_ = [o_.matrix_world @ v_.co for o_ in [tg8] + [c_ for c_ in tg8.children if c_.type == "MESH"] for v_ in o_.data.vertices]
        card_m = min(dpl - (w_ - C_).dot(Fw) for w_ in W_)
        hand_m = 9.0
        for w_ in W_:
            dw = (w_ - C_).dot(Fw); pw = C_ + (w_ - C_) * (dh / max(1e-6, dw))
            if (pw - H_).length < HR8: hand_m = min(hand_m, dh - dw)
        pv_ = tp8.matrix_world.translation; tipw = max([tg8.matrix_world @ v_.co for v_ in tg8.data.vertices], key=lambda w_: (w_ - pv_).length)
        off = min((C_ + (w_ - C_) * (dh / max(1e-6, (w_ - C_).dot(Fw))) - H_).length for w_ in W_) / HR8   # nearest tongue point to the hand centre, on screen
        worst8[0] = min(worst8[0], card_m); worst8[1] = min(worst8[1], hand_m)
        if off > worst8[2] and f8 not in [a_ for a_, b_ in _strokes8(s8)] + [b_ for a_, b_ in _strokes8(s8)] + [a_ - 1 for a_, b_ in _strokes8(s8)] + [a_ + 1 for a_, b_ in _strokes8(s8)] + [b_ - 1 for a_, b_ in _strokes8(s8)]:
            worst8[2] = off; worst8[3] = f8
    print("r8 CHECK cow%d %s hand: tongue min %.3f m in front of his card, min %.3f m in front of the hand disc, mid-stroke nearest tongue point to the hand centre <= %.2f hand radii (f%s)" % (sd8, s8, worst8[0], worst8[1], worst8[2], worst8[3]), flush=True)
'''
INJECT += [('FACEPNG = TR.paint_faces(TOONS, FR)\n', _LICK, "before")]
