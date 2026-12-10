# S2a: hand3's acting after 1b (exec'd inside anim_r4_s1b3.py's globals by anim_r4_s2a.py, before H.solve)
# Every channel touched here first gets a key at f107 equal to its 1b value there: toonrig's mono-cubic has zero slope at an
# end key and a flat segment keeps it zero, so 1b's frames 1-107 are unchanged (checked against the v5 render at S2 f0).
def S2F(s): return NB + s
_S2_CH = set(H.ch) | {"dx", "hop", "lean", "squash", "tilt", "hdy", "hat_tilt", "hat_lift", "look", "eo", "ew", "arc", "brow", "brow_lift",
                      "mo_open", "mo_smile", "mo_wide", "mo_asym", "mo_teeth", "lLx", "lLy", "lRx", "lRy", "gL", "gR", "aLx", "aLy", "fL", "sweat"}
H.key(NB, **{c_: H.val(c_, NB) for c_ in _S2_CH})
def k2(s, **v): H.key(S2F(s), **v)

# ---- the scoot: two butt-shuffles left toward the hat (head units; the legs and the propping hands come along)
SC_KEYS = [(0, 0.0), (2, 0.0), (4, -0.82), (5, -0.90), (7, -1.72), (8, -1.80)]
def SC(f):   # scoot offset (head units) at ranch frame f; 0 for all of 1b
    s = f - NB
    if s <= 0: return 0.0
    return TR.mono_cubic([(float(x), y) for x, y in SC_KEYS], s)
for s_, v_ in SC_KEYS:
    k2(s_, dx=DXS + v_, lLx=DXS + 1.63 + v_, lRx=DXS + 2.03 + v_)
k2(2, hop=HSIT); k2(3, hop=HSIT + 0.10); k2(4.5, hop=HSIT); k2(6, hop=HSIT + 0.10); k2(7.5, hop=HSIT)
k2(2, lean=-24); k2(3.5, lean=-19); k2(5, lean=-26); k2(6.5, lean=-20); k2(8, lean=-30)
k2(9, lean=-40)                                   # leans right back to reach the hat
k2(11, lean=-16); k2(13, lean=-5); k2(16, lean=-8)   # swings up, sits up for the slap
k2(18, lean=-11); k2(22, lean=-10); k2(30, lean=-10)  # the flinch leans him away; then sits glaring
# ---- the squash / head on the slap and the flinch
k2(12, squash=1.04, hdy=0.0, tilt=-4); k2(13, squash=0.90, hdy=-0.05, tilt=6); k2(15, squash=1.02, hdy=0.0, tilt=-2)
k2(16, squash=1.0, tilt=-2); k2(18, squash=0.88, hdy=-0.07, tilt=-13, hop=HSIT - 0.03); k2(22, squash=1.0, hdy=0.0, tilt=-4, hop=HSIT)
for i_, s_ in enumerate(range(24, 44, 3)): k2(s_, tilt=-4 + (3 if i_ % 2 else -2), hdy=0.02 if i_ % 2 else -0.01)   # fist-shake rhythm
# ---- the hat on his head after the slap: crooked, and more so when the tongue goes over it
k2(12, hat_tilt=-12, hat_lift=-0.06); k2(13, hat_tilt=-20, hat_lift=-0.10); k2(17, hat_tilt=-20, hat_lift=-0.10)
k2(19, hat_tilt=-31, hat_lift=-0.05); k2(23, hat_tilt=-28, hat_lift=-0.08)
# ---- the face (quick changes, brief peaks)
k2(1, look=-0.9, eo=0.9, ew=0.35, arc=0.0, brow=0.2, brow_lift=0.15, mo_open=0.25, mo_smile=-0.3, mo_wide=0.8, mo_teeth=0.0, sweat=0)   # where's my hat
k2(3, eo=0.55, ew=0.0, brow=-0.1, mo_open=0.3, mo_wide=0.6, mo_teeth=0.7, mo_smile=-0.2)   # grunt, scooting
k2(8, look=-1.0, eo=0.8, brow=0.1, mo_open=0.15, mo_teeth=0.2)
k2(10, look=-0.3, eo=0.7, mo_smile=0.3, mo_open=0.1)
k2(12, eo=0.0, arc=-0.4, mo_open=0.35, mo_teeth=0.8, mo_smile=0.0)        # squeezes his eyes for the slap
k2(13, eo=0.0, arc=-0.6, mo_open=0.5, mo_wide=1.0, mo_teeth=1.0, brow=0.3)
k2(15, eo=0.6, ew=0.0, arc=0.35, look=0.3, brow=-0.12, brow_lift=0.0, mo_open=0.05, mo_smile=0.85, mo_wide=1.05, mo_teeth=0.0, mo_asym=0.5)   # smug
k2(17, eo=0.0, arc=-0.6, brow=0.35, mo_open=0.65, mo_wide=1.25, mo_teeth=1.0, mo_smile=-0.45, sweat=1)   # FLINCH: the tongue on his hat
k2(22, eo=0.55, ew=0.0, arc=0.0, look=0.9, brow=-0.32, brow_lift=0.0, mo_open=0.12, mo_smile=-0.55, mo_wide=0.9, mo_teeth=0.6, sweat=0)   # glares up at the cow
for i_, s_ in enumerate(range(25, 44, 3)): k2(s_, mo_open=0.35 if i_ % 2 else 0.08, mo_teeth=0.8 if i_ % 2 else 0.4)   # grumbling
# ---- arms: R stays propped behind him all through; L: ground -> reach -> the hat -> slap -> pat -> ground -> a shaking fist
k2(0, gL=1.0, gR=1.0); k2(21, gL=1.0); k2(24, gL=0.0, aLx=0.95, aLy=4.55, fL=1)
for i_, s_ in enumerate(range(26, 44, 3)): k2(s_, aLx=0.95 if i_ % 2 else 1.05, aLy=4.75 if i_ % 2 else 4.35)

S2HAT = dict(PL=None, A_LAND=None)   # filled by s2a_tail.py (the hat's landing spot from 1b's flight)
def _g_ground(dxu):
    def fn(f):
        q_, X_, Y_, Z_ = H.frame_axes(f); Xh = Vector((X_.x, X_.y, 0)).normalized()
        P = HX0 + Xh * ((dxu + SC(f)) * H.u); P.z = gz(P.x, P.y) + 0.03; return P
    return fn
_GL, _GR = _g_ground(DXS - 1.25), _g_ground(DXS - 0.95)
def _hat_rig_top(f):   # the rig's hat placement this frame (pose() places the hat before the arms): its top-centre
    return H.o_hat.matrix_world @ S2HAT_TOP_L if "S2HAT_TOP_L" in globals() else H.o_hat.matrix_world.translation
def _grab_L(f):
    s = f - NB
    if s <= 7: return _GL(f)
    if s <= 9:   # the hand lifts off the ground and reaches over to the hat's near brim
        u = (s - 7) / 2.0; u = u * u * (3 - 2 * u); P = _GL(f).lerp(S2HAT["handle0"], u); P.z += 0.10 * math.sin(math.pi * u); return P
    if s <= 13: return S2_hat_carry(f)[0] + S2HAT["hold"](f)
    if s <= 15: return _hat_rig_top(f) + Vector((0, 0, 0.02))      # pats it down
    if s <= 18:
        u = (s - 15) / 3.0; u = u * u * (3 - 2 * u); P = (_hat_rig_top(f) + Vector((0, 0, 0.02))).lerp(_GL(f), u); return P
    return _GL(f)
H.grab["L"] = _grab_L; H.grab["R"] = _GR
log("S2 hand3 keyed: scoot %.2f m, slap s13, flinch s17, fist s24-38" % (-1.80 * H.u))
