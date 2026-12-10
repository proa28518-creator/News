"""r5 acting test for 1a (2026-12-02), injected by shot_bake.py --inject. User: mouths not synced to the words, faces rigid,
"they're not actually standing on the fence", no shadows on the laughing cowhands.
 - hand2's yell gets real lip sync from the VO ("Salt! He'll drive him crazy!", 5.40-7.30 s; 1a frame 1 = 0.0 s)
 - the cowhands stood 0.28 m behind the fence, their boots in mid-air at bottom-rail height (measured: rail outer face at the
   fence line, rail top z 0.478). Now: they stand 6 cm behind the rails, boots planted ON TOP of the bottom rail (feet IK),
   legs straight-ish (the hips sit at the rail top, so nothing folds).
The rig's new life layer, snappier faces, Rick-style mouths and sun-facing shadow twins come from rig/toonrig.py +
chars/cast.py for every toon."""
INJECT = [
    ('HAND_AT = {n: Vector((x, fence_y(x) - 0.28, 0)) for n, x in HX.items()}', 'HAND_AT = {n: Vector((x, fence_y(x) - 0.06, 0)) for n, x in HX.items()}', "replace"),
    ('RUNG = 0.45 ', 'RUNG = 0.478 ', "replace"),
    ('for t_ in TOONS: t_.solve(FR)\n', '''h2.speak([(5.40, 7.30)], 0.0, os.path.join(HERE, "audio", "vo_words.json"), os.path.join(HERE, "audio", "vo.mp3"),
         fps=FPS, gain=1.8, nf=NE)
print("r5: hand2 lip sync on %d frames" % len(h2.talk), flush=True)
''', "before"),
    ('# ...and "holding onto the fence": both hands rest ON the top rail', '''# r5: boots ON the bottom rail - each foot planted on the rail's top surface (ray cast), 11 cm either side of the man
_BR5 = bpy.data.objects.get("fence_rails"); bpy.context.view_layer.update()
_BV5 = R4.bvh_world([_BR5]) if _BR5 else None
def _brail_top(x):
    best = None
    for dy in (0.0, 0.03, 0.06, 0.09):
        h_ = _BV5.ray_cast(Vector((x, fence_y(x) + dy, gz(x, fence_y(x)) + 0.75)), Vector((0, 0, -1)), 0.6) if _BV5 else (None,)
        if h_[0] is not None and (best is None or h_[0].z > best.z): best = h_[0].copy()
    return best
# each boot goes to the point on the rail top that sits straight under its own hip IN THIS FRAME'S VIEW (legs parallel, never
# crossed): a fixed spot 10 cm nearer the lens slid sideways under the oblique camera and the legs crossed (r5 v1 f140)
def _foot_on_rail(t_, sg):
    side = "L" if sg < 0 else "R"; x0 = HAND_AT[t_.name].x
    _pz = _brail_top(x0); zt = (_pz.z if _pz is not None else gz(x0, fence_y(x0)) + 0.478) + 0.01
    def fn(f):
        q_, X_, Y_, Z_ = t_.frame_axes(f); O_ = Vector(t_.root_fn(f))
        want = t_.hp[side].x + sg * 0.04 + t_.solved.get(int(round(f)), {}).get("dx", 0.0)
        def px(u): return t_.to_plane(O_, X_, Y_, Z_, Vector((u, fence_y(u) + 0.045, zt)))[0].x - want
        a_, b_ = x0 - 0.7, x0 + 0.7; fa = px(a_)
        if (fa > 0) == (px(b_) > 0): u_ = x0 + sg * 0.11
        else:
            for _ in range(28):
                m_ = (a_ + b_) / 2; fm = px(m_)
                if (fm > 0) == (fa > 0): a_, fa = m_, fm
                else: b_ = m_
            u_ = (a_ + b_) / 2
        # r5 v9: the boot sits on the rail's lens-side top edge, at the rail's real depth (the shin angles forward to it from
        # the hip, which stands behind the fence - the middle rail stays in front of the leg); at the card's own depth the boot
        # was under the ground behind the fence and vanished
        P_ = Vector((u_, fence_y(u_), zt)); C_ = t_.cam.matrix_world.translation; d_ = Vector((C_.x - P_.x, C_.y - P_.y, 0.0))
        if d_.length > 1e-6: d_.normalize()
        return P_ + d_ * 0.05
    return fn
for t_ in (h1, h2, h3):
    for s_, sg_ in (("L", -1), ("R", 1)): t_.plant[s_] = _foot_on_rail(t_, sg_)
    for V_ in t_.solved.values(): V_["pL"] = V_["pR"] = 1.0
print("r5: cowhand boots on the bottom rail, z %.3f" % t_.plant["L"](1).z, flush=True)
''', "before"),
    ('print("fence hands on the rail, rail z %.2f" % _rail_top(HAND_AT["hand2"].x).z, flush=True)\n', '''
# r5 v7 (user: "make it to where they're actually holding the fence and the arms are attached to it"): each hand grips the top
# rail straight under its own shoulder (found per frame in the view, like the boots), on the rail's lens-side top edge - the
# old grips 0.62 m out to the sides were past arm's reach, so the hands hung short of the rail in front of the chest
def _hand_on_rail(t_, sg):
    side = "L" if sg < 0 else "R"; x0 = HAND_AT[t_.name].x
    def fn(f):
        q_, X_, Y_, Z_ = t_.frame_axes(f); O_ = Vector(t_.root_fn(f))
        V_ = t_.solved.get(int(round(f)), {})
        want = t_.sh[side].x + sg * 0.1 + V_.get("dx", 0.0)
        def top(u): return _rail_top(u)
        def px(u): return t_.to_plane(O_, X_, Y_, Z_, top(u))[0].x - want
        a_, b_ = x0 - 0.8, x0 + 0.8; fa = px(a_)
        if (fa > 0) == (px(b_) > 0): u_ = x0 + sg * 0.15
        else:
            for _ in range(22):
                m_ = (a_ + b_) / 2; fm = px(m_)
                if (fm > 0) == (fa > 0): a_, fa = m_, fm
                else: b_ = m_
            u_ = (a_ + b_) / 2
        P_ = top(u_); C_ = t_.cam.matrix_world.translation; d_ = Vector((C_.x - P_.x, C_.y - P_.y, 0.0))
        if d_.length > 1e-6: d_.normalize()
        return P_ + d_ * 0.04 + Vector((0, 0, 0.02))
    return fn
for t_ in (h1, h2, h3):
    for s_, sg_ in (("L", -1), ("R", 1)): t_.grab[s_] = _hand_on_rail(t_, sg_)
print("r5 v7: cowhand hands grip the top rail under the shoulders", flush=True)
''', "after"),
    ('def hand_root(n): P_ = HAND_AT[n]; return (lambda f, P_=P_: Vector((P_.x, P_.y, gz(P_.x, P_.y) + RUNG)))\n', '''
# r5 v8 (user: "their bodies cannot be going through the fence"): a card faces the lens but the fence runs at an angle to it,
# so a card standing 6 cm behind the rail line crossed the fence plane - one leg behind the middle rail, the other in front.
# Each cowhand now stands far enough behind the fence that his WHOLE card (arms out, hat on) is behind it in every frame of
# the shot, on the camera ray through the bottom rail's top - so his boots still land on that rail on screen - and is scaled
# up by the extra distance so he reads the same size. Arms reach forward over the top rail in 3D to grip it.
_FRB8 = bpy.data.objects.get("fence_rails"); bpy.context.view_layer.update()
_FRBV8 = R4.bvh_world([_FRB8]) if _FRB8 else None
def _bot_top8(x):
    best = None
    for dy in (-0.06, -0.03, 0.0, 0.03, 0.06):
        h_ = _FRBV8.ray_cast(Vector((x, fence_y(x) + dy, gz(x, fence_y(x)) + 0.75)), Vector((0, 0, -1)), 0.6) if _FRBV8 else (None,)
        if h_[0] is not None and (best is None or h_[0].z > best.z): best = h_[0].copy()
    return best if best is not None else Vector((x, fence_y(x), gz(x, fence_y(x)) + RUNG))
def _ray_root8(x, D):
    T_ = _bot_top8(x) + Vector((0, 0, 0.01))
    def at(f):
        C_ = cam_full(max(1, min(NE, 171, int(round(f)))))[0]   # fixed in the world once the fence moment ends (clip A cranes away)
        def g_(s_): P_ = C_ + (T_ - C_) * s_; return P_.y - (fence_y(P_.x) - D)
        lo, hi = 1.0, 5.0
        if g_(hi) > 0: return C_ + (T_ - C_) * hi
        for _ in range(40):
            m_ = (lo + hi) / 2
            if g_(m_) > 0: lo = m_
            else: hi = m_
        return C_ + (T_ - C_) * ((lo + hi) / 2)
    return at
def _card_axes8(f):
    loc_, at_, _l = cam_full(max(1, min(NE, int(round(f))))); v_ = (at_ - loc_).normalized()
    X_ = Vector((v_.y, -v_.x, 0)).normalized(); Y_ = X_.cross(v_).normalized()
    if Y_.z < 0: Y_ = -Y_
    if X_.dot(v_.cross(Y_)) < 0: X_ = -X_
    return X_, Y_
def _need_D8(x, H_):
    u_ = H_ * 1.3 / 6.02   # the card is scaled up afterwards by the extra distance (~1.1-1.3x)
    for i_ in range(45):
        D_ = 0.06 + 0.04 * i_; rf = _ray_root8(x, D_); ok = True
        for f in range(84, min(NE, 171) + 1, 4):
            O_ = rf(f); X_, Y_ = _card_axes8(f)
            for k_ in (-1.5, -0.75, 0.0, 0.75, 1.5):
                for h_ in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.2):
                    P_ = O_ + X_ * (k_ * u_) + Y_ * (h_ * u_)
                    if P_.y > fence_y(P_.x) - 0.05: ok = False; break
                if not ok: break
            if not ok: break
        if ok: return D_
    return 0.06 + 0.04 * 44
_HROOT8 = {}; _HSC8 = {}
for _n8, _H8 in (("hand1", 1.85), ("hand2", 1.85), ("hand3", 1.82)):
    _x8 = HX[_n8]; _D8 = _need_D8(_x8, _H8); _HROOT8[_n8] = _ray_root8(_x8, _D8)
    _c8 = cam_full(150)[0]; _v8 = (cam_full(150)[1] - _c8).normalized()
    _d_old = (Vector((_x8, fence_y(_x8) - 0.06, gz(_x8, fence_y(_x8)) + RUNG)) - _c8).dot(_v8); _d_new = (_HROOT8[_n8](150) - _c8).dot(_v8)
    _HSC8[_n8] = _d_new / _d_old
    print("r5 v8: %s stands %.2f m behind the fence, scaled x%.3f" % (_n8, _D8, _HSC8[_n8]), flush=True)
def hand_root(n): return _HROOT8[n]
''', "replace"),
    ('h1 = TR.Toon("hand1", "hand1", 1.85,', 'h1 = TR.Toon("hand1", "hand1", 1.85 * _HSC8["hand1"],', "replace"),
    ('h2 = TR.Toon("hand2", "hand2", 1.85,', 'h2 = TR.Toon("hand2", "hand2", 1.85 * _HSC8["hand2"],', "replace"),
    ('h3 = TR.Toon("hand3", "hand3", 1.82,', 'h3 = TR.Toon("hand3", "hand3", 1.82 * _HSC8["hand3"],', "replace"),
    ('    return p_ + d_ * (0.2 * _h2w(f))\n', '    return p_   # r5 v8: no slide toward the lens - it pushed him through the fence\n', "replace"),
]
