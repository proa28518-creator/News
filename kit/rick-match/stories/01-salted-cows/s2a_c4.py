# S2a: c4 after 1b (exec'd inside anim_r4_s1b3.py's globals by anim_r4_s2a.py, after 1b's face strokes)
# follows him two steps as he scoots, stretches its neck over his legs and licks the top of his hat, then bobs, pleased.
# Every fcurve gets a key at f108 equal to its f107 value first: Blender's auto-clamped handle at f107 stays flat (1b unchanged).
import numpy as _np
ADV0 = 1.80 * H.u                       # his scoot, metres: c4 keeps the same distance to him as at the end of 1b
def kpump(f, v): ctl4.scale.x = v; ctl4.keyframe_insert("scale", index=0, frame=f)
kt(NB + 1, 0.05); kh(NB + 1, P_UP * 0.3, 0.06, -0.04); kpump(NB + 1, 1.0)
# ---- the hat's crown top in the hat card's local frame (from hat.png's opaque pixels)
def _hat_img():
    for m_ in H.o_hat.data.materials:
        if m_ and m_.use_nodes:
            for n_ in m_.node_tree.nodes:
                if n_.type == "TEX_IMAGE" and n_.image and "hat" in os.path.basename(n_.image.filepath).lower() and "_n" not in os.path.basename(n_.image.filepath).lower(): return n_.image
    return None
_im = _hat_img(); _vx = [v.co.x for v in H.o_hat.data.vertices]; _vy = [v.co.y for v in H.o_hat.data.vertices]
HX0L, HX1L, HY0L, HY1L = min(_vx), max(_vx), min(_vy), max(_vy)
if _im is not None:
    _w, _h = _im.size; _px = _np.array(_im.pixels[:], dtype=_np.float32).reshape(_h, _w, 4)[:, :, 3]
    _rows = [r for r in range(_h) if (_px[r] > 0.5).any()]; _top = max(_rows)
    _band = [c for r in range(max(0, _top - max(2, _h // 40)), _top + 1) for c in _np.nonzero(_px[r] > 0.5)[0]]
    _vt = (_top + 0.5) / _h; _ul, _ur = (min(_band) + 0.5) / _w, (max(_band) + 0.5) / _w
    _span = lambda r: (lambda nz: int(nz.max() - nz.min()) if nz.size > 1 else 0)(_np.nonzero(_px[r] > 0.5)[0])
    _wide = [r for r in _rows if _span(r) > 0.85 * max(_span(r2) for r2 in _rows)]
    _vb = ((min(_wide) + max(_wide)) / 2 + 0.5) / _h if _wide else 0.2   # the brim (the widest rows)
else:
    _vt, _ul, _ur, _vb = 0.95, 0.35, 0.65, 0.2
def hat_local(u, v): return Vector((HX0L + (HX1L - HX0L) * u, HY0L + (HY1L - HY0L) * v, 0.0))
S2HAT_TOP_L = hat_local((_ul + _ur) / 2, _vt)
S2HAT_CROWN = (_ul, _ur, _vt, _vb)
log("hat crown uv: x %.2f-%.2f top %.2f brim %.2f" % (_ul, _ur, _vt, _vb))
def crown_pt(f, w, dv=0.0, out=0.03):   # w 0 = crown's left top corner .. 1 = right; on the hat card at frame f
    sc.frame_set(int(f)); H.pose(int(f)); bpy.context.view_layer.update()
    P = H.o_hat.matrix_world @ hat_local(_ul + (_ur - _ul) * w, _vt - dv)
    return P + (cam.matrix_world.translation - P).normalized() * out
# ---- solve the lick reach at mid-lick (s18): how far it steps (+extra), neck pitch, neck stretch
FS_ = NB + 18
MSTAR = crown_pt(FS_, 0.85, 0.02, 0.0) + Vector((0.18, -0.06, 0.10))   # its mouth just right of and above the crown
best = None
for ex_ in (0.0, 0.1, 0.2, 0.3):
    kt(FS_, ADV0 + ex_ + 0.13)
    for pu_ in (1.0, 1.1, 1.2, 1.3, 1.4):
        kpump(FS_, pu_)
        for p_ in _np.linspace(-0.6, 0.4, 11):
          for yw_ in (0.0, -0.15, -0.3, -0.45):
            kh(FS_, float(p_), yw_, 0.06); m_ = mouth_w(c4, FS_)
            sc_ = (m_ - MSTAR).length + 0.2 * ex_ + 0.10 * (pu_ - 1.0) + 0.03 * abs(yw_)
            if best is None or sc_ < best[0]: best = (sc_, ex_, pu_, float(p_), (m_ - MSTAR).length, m_.copy(), yw_)
_, EX4, PUMP4, PLK, MISS4, M4BEST, YW4 = best
log("   lick target %s mouth %s crown(top-right) %s" % (tuple(round(v, 2) for v in MSTAR), tuple(round(v, 2) for v in M4BEST), tuple(round(v, 2) for v in crown_pt(FS_, 0.85, 0.02, 0.0))))
ADV = ADV0 + EX4
log("c4 lick solve: step %.2f m (+%.2f), neck stretch %.2f, pitch %.2f, yaw %.2f, mouth miss %.3f m" % (ADV, EX4, PUMP4, PLK, YW4, MISS4))
# ---- the keys: two walking steps (s3-15) with a short Walk strip, the lunge-lick (s16-21), then pleased bobs
kt(NB + 3, 0.07); kt(NB + 15, ADV + 0.05); kt(FS_, ADV + 0.13); kt(NB + 23, ADV + 0.06); kt(NT + 4, ADV + 0.08)
kh(NB + 8, P_UP * 0.2, -0.04, 0.03); kh(NB + 13, PLK * 0.6 + P_UP * 0.15, YW4 * 0.5, 0.04); kh(NB + 16, PLK, YW4, 0.05); kh(FS_, PLK, YW4, 0.06)
kh(NB + 21, PLK + 0.03, YW4 * 0.7, 0.04); kh(NB + 25, PLK + 0.25, -0.05, -0.06); kh(NB + 29, PLK + 0.10, 0.04, 0.05); kh(NB + 33, PLK + 0.28, -0.04, -0.05)
kh(NB + 37, PLK + 0.12, 0.03, 0.04); kh(NT + 4, PLK + 0.22, 0.0, 0.0)
kpump(NB + 12, 1.0 + (PUMP4 - 1.0) * 0.4); kpump(NB + 16, PUMP4); kpump(FS_, PUMP4); kpump(NB + 21, PUMP4); kpump(NB + 27, 1.04); kpump(NT + 4, 1.0)
for fc_ in (ctl4.animation_data.action.fcurves if ctl4.animation_data and ctl4.animation_data.action and hasattr(ctl4.animation_data.action, "fcurves") else []):
    for kp_ in fc_.keyframe_points: kp_.interpolation = "BEZIER"
_ad4 = c4["arm"].animation_data; _wk = R4.cow_act("Walk")
if _wk is not None:
    _sm = max(0.25, (ADV / 12.0) * 1.25 / max(1e-3, vW)); _L = max(1.0, _wk.frame_range[1] - _wk.frame_range[0])
    _st = R4._strip(_ad4, _wk, NB + 2, NB + 16, 3, "s2step"); _st.scale = 1.0 / _sm; _st.repeat = max(1.0, (14.0) / (_L / _sm)); _st.blend_out = 3
    log("c4 S2 step strip: speed_mul %.2f" % _sm)
# ---- the hat lick: one stroke from the crown's right shoulder over the top to its left, s16-21
def _hat_lick_t(f):
    u = min(1.0, max(0.0, (f - (NB + 16)) / 5.0)); u = u * u * (3 - 2 * u)
    return crown_pt(f, 0.95 - 0.75 * u, 0.06 * (1 - u), 0.03)
S3_ = R4.aim_stroke(c4["piv"], c4["tg"], NB + 16, NB + 21, _hat_lick_t, tip=tip4)
log("c4 hat stroke (f, stretch)", S3_)
