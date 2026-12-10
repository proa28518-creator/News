"""Clip A 1a camera v3 (2026-12-03): cam2 with ONE change - the turn back to the farmer starts at f160 (from wherever the
old camera is) and lands at f204, instead of 172->200. motion_check flagged the 29-frame turn (peak 6.3 fw/s, accel 18);
44 frames brings the peak accel under the limit. Holds on the farmer to the cut at f216, as cam2."""
INJECT = [
    ('cam.data.lens = 28.0; cam.data.dof.aperture_fstop = 2.8\n', '''import camlib as _CLA
_CF0 = cam_full
_l60, _a60, _n60 = _CF0(160)
_PATHA = _CLA.EaseTurn([(160, _l60, _a60, _n60),
                        (204, (-1.58, 1.38, 1.63), (-1.15, 4.45, 1.32), 34.5), (216, (-1.56, 1.52, 1.63), (-1.15, 4.45, 1.33), 36.0), (234, (0.5, -17, 14), (-0.5, 9, 5.5), 22.0)])
def cam_full(f, _c=_CF0):   # clip A: the turn to the farmer from f160
    return _PATHA.at(f) if f >= 160 else _c(f)
''', "before"),
]
