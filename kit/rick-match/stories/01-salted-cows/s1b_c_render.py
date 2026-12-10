"""s1b: shot C render loop, exec'd inside anim_r4_ranch.py after s1b_c_stage.py (uses its dof_at, lantern_at, hat_override, ...).
Per frame: FlowCam lens, the DOF plan, the lantern's slow (<2 Hz, <=3.7 %) flicker, the sky drift, the posed cards + the hat."""
TRK_C = TR.toon_track(TOONS)
def trk_c():
    pts = TRK_C() + [head_w(c) for c in (C1, C2, C4, C5, B1, B2)]
    l_, a_, _ = PATH.at(sc.frame_current); return pts + [a_ + Vector(o) for o in ((0, 0, 0), (1, 0, 1), (-1, 0, 1), (0, 1, 0.5))]
for f in FRAMES:
    sc.frame_set(f)
    l_, a_, n_ = PATH.at(f); cam.data.lens = n_
    foc, fst = dof_at(f); cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = max(0.3, (foc - l_).length)
    if LANT_GLOW: LANT_GLOW.data.energy = lantern_at(f)
    def pose_all(f_, sub):
        if SKYROT: SKYROT(f_ + sub)
        for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
        hat_override(f_, sub)
    TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % f), f, pose_all, MB_SUBS, SPP, trk_c, step=0.01, n_max=3)
    print("frame %d  %.1fs" % (f, time.time() - t0), flush=True)
