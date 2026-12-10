"""Clip A, 1a layer camera (2026-12-02): injected into anim_r4_s1a.py by shot_bake.py --inject, so the toon cards are posed
for the new camera (they are laid out on the camera's view and can't be re-aimed after the bake). From f172 ("And he did")
the camera turns back to the farmer, lands on him, HOLDS on him to f216 (the cut to the night layer at 9.0 s; r6 2026-12-03, no zoom-out before the cut), then cranes up to the locked aerial (A_LOC/A_AT, storyboard v5).
The herd placement in the script already keeps cows off the camera path (it reads cam_full)."""
INJECT = [
    ('cam.data.lens = 28.0; cam.data.dof.aperture_fstop = 2.8\n', '''import camlib as _CLA
_PATHA = _CLA.EaseTurn([(171, (-3.37, -0.60, 1.98), (-1.72, -3.38, 1.90), 25.3), (200, (-1.60, 1.45, 1.62), (-1.15, 4.45, 1.30), 35.0),
                        (204, (-1.58, 1.38, 1.63), (-1.15, 4.45, 1.32), 34.5), (216, (-1.56, 1.52, 1.63), (-1.15, 4.45, 1.33), 36.0), (234, (0.5, -17, 14), (-0.5, 9, 5.5), 22.0)])
_CF0 = cam_full
def cam_full(f, _c=_CF0):   # clip A: the new camera from f172
    return _PATHA.at(f) if f >= 172 else _c(f)
''', "before"),
]
