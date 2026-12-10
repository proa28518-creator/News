"""S2 corral render loop + checks, exec'd at the end of anim_r4_ranch.py (via anim_r4_s2c.py) in place of 1b's render.
Writes S2 numbering: ranch f -> OUT/f%04d.png % (f - NF_B)   (ranch f107 = S2 f0000, the seam frame)."""
import json
import s2lib as L2
from mathutils.bvhtree import BVHTree
hat_calibrate()
CB = L2.CloudBank(cam, ROOT)
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- checks over every S2 corral frame (s0-38)
SC_F = list(range(NF_B, NF + 1))
rows = L2.cam_rows(PATH.at, NF_B, NF)
pk = max(rows, key=lambda r: r["rot_fws"])
still = [r["f"] - NF_B for r in rows if r["rot_fws"] < 1e-3 and r["trans_ms"] < 1e-3]
CHK["s2c"]["camera"] = dict(peak_rot_fws=pk["rot_fws"], peak_s2f=pk["f"] - NF_B, top_el_max=max(r["top_el"] for r in rows), still_s2f=still,
                            min_z=min(r["z"] for r in rows))
# the seam: 1b's f106->f107 step vs S2 f0->f1 (velocity carried, no stall)
def _cstep(fa, fb):
    la, aa, _ = PATH.at(fa); lb, ab, _ = PATH.at(fb); return round((lb - la).length * FPS, 3), round((ab - aa).length * FPS, 3)
CHK["s2c"]["seam_speed"] = dict(b1_f106_107=_cstep(NF_B - 1, NF_B), s2_f0_1=_cstep(NF_B, NF_B + 1), s2_f1_2=_cstep(NF_B + 1, NF_B + 2))
log("[s2c] CHK camera (corral S2 f0-38): peak rotation %.2f fw/s at S2 f%d, top of frame max %.1f deg, still %s, seam speeds %s" % (
    pk["rot_fws"], pk["f"] - NF_B, CHK["s2c"]["camera"]["top_el_max"], still, CHK["s2c"]["seam_speed"]))

def _inside(bv, p):
    odd = 0
    for d in (Vector((0.31, 0.17, 1.0)), Vector((-0.6, 0.45, 0.2)), Vector((0.2, -0.8, -0.3))):
        d = d.normalized(); o_ = p.copy(); k_ = 0
        for _ in range(40):
            h_ = bv.ray_cast(o_, d, 50.0)
            if h_[0] is None: break
            k_ += 1; o_ = h_[0] + d * 1e-4
        odd += k_ % 2
    return odd >= 2
def _cards_bvh(t_):
    dg = bpy.context.evaluated_depsgraph_get(); V, P = [], []
    for o in (t_.o_body, t_.o_head, t_.o_face, t_.o_hat, t_.o_tails):
        if o is None or o.type != "MESH": continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world; b = len(V)
        V += [mw @ v.co for v in me.vertices]; P += [[b + i for i in p.vertices] for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, P) if P else None
GAP = dict(c4_static=(9.0, 0), c4_Hcard=(9.0, 0), cam_static=(9.0, 0, ""), cam_cow=(9.0, 0), hat_land_jump=0.0, H_root_static=(9.0, 0))
CAMSTAT = {"fence": BV_FENCE, "stat": BV_STAT}
prev_hat = None
for f in SC_F:
    sc.frame_set(f); h_pose(f); hat_override(f, 0.0); bpy.context.view_layer.update()
    s = f - NF_B
    P4 = R4.cow_points(C4["arm"], C4["seed"], 4)
    for p in P4[::2]:
        d = R4.signed_near(BV_STAT, p, 0.5)
        if d is not None and d < 0 and not _inside(BV_STAT, p): d = -d
        if d is not None and d < GAP["c4_static"][0]: GAP["c4_static"] = (round(d, 3), s)
    hb = _cards_bvh(H)
    if hb:
        for p in P4[::2]:
            h_ = hb.find_nearest(p, 0.5)
            if h_[0] is not None and h_[3] < GAP["c4_Hcard"][0]: GAP["c4_Hcard"] = (round(h_[3], 3), s)
    c_ = PATH.at(f)[0]
    for nm, bv in CAMSTAT.items():
        if bv is None: continue
        h_ = bv.find_nearest(c_, 3.0)
        if h_[0] is not None and h_[3] < GAP["cam_static"][0]: GAP["cam_static"] = (round(h_[3], 3), s, nm)
    for c in COWS:
        d = (R4.top_of(c["arm"]).location - c_).length
        if d < GAP["cam_cow"][0]: GAP["cam_cow"] = (round(d, 3), s)
    if HAT is not None:
        hp = HAT.matrix_world.translation.copy()
        if prev_hat is not None and FL - 4 <= f <= FL + 2: GAP["hat_land_jump"] = max(GAP["hat_land_jump"], round((hp - prev_hat).length, 3))
        prev_hat = hp
CHK["s2c"]["gaps"] = GAP
log("[s2c] CHK gaps (corral S2 f0-38):", GAP)

# ---------------------------------------------------------------- render
card_max = (0.0, 0, "")
if "--simonly" not in a:
    for f in FRAMES:
        if f < NF_B: continue
        sc.frame_set(f)
        l_, a_, n_ = PATH.at(f); cam.data.lens = n_
        foc, fst = dof_at(f); cam.data.dof.use_dof = dof_on(f); cam.data.dof.aperture_fstop = fst; cam.data.dof.focus_distance = max(0.3, (foc - l_).length)
        if LANT_GLOW: LANT_GLOW.data.energy = lantern_at(f)
        def pose_all(f_, sub):
            if SKYROT: SKYROT(f_ + sub)
            CB.update(f_ - NF_B + sub)
            for t_ in TOONS: t_.pose(f_, FACEPNG[(t_.name, f_)], sub)
            hat_override(f_, sub)
        pose_all(f, 0.0); bpy.context.view_layer.update()
        for t_ in TOONS:
            for o in (t_.o_body, t_.o_head, t_.o_face, t_.o_hat, t_.o_tails):
                if o is None: continue
                ang_ = L2.card_angle_deg(o, cam)
                if ang_ > card_max[0]: card_max = (ang_, f - NF_B, o.name)
        TR.render_mblur(sc, os.path.join(OUT, "f%04d.png" % (f - NF_B)), f, pose_all, (0.0,), SPP, None)
        print("frame S2 %d (ranch %d)  %.1fs" % (f - NF_B, f, time.time() - t0), flush=True)
CHK["s2c"]["card_parallel_max_deg"] = (round(card_max[0], 3), card_max[1], card_max[2])
log("[s2c] CHK cards: max card-vs-camera angle %.3f deg (S2 f%d, %s)" % card_max)
CHK["s2c"]["log"] = S2LOG
json.dump(CHK, open(os.path.join(OUT, "s2_corral_checks.json"), "w"), indent=1, default=str)
print("DONE", flush=True)
