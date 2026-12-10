"""A bigger, fatter cartoon tongue for the lick strokes (2026-12-04, user: "the tongue ... looks kind of weird").
The rest tongue is small, so reaching a hand or a face stretched it to 2.3x its length while thinning it: a long pink
needle. aim_big is r4lib.aim_key with the tongue drawn at TB x its rest size in every axis (a broad, thick cartoon
tongue), the stretch measured against that bigger tongue (so it stays near 1x) and NO thinning when it stretches.
Use: R4.aim_key = bigtongue.aim_big while aim_stroke runs (aim_stroke looks aim_key up in r4lib's globals)."""
import bpy, math
from mathutils import Vector, Matrix, Euler

TB = 1.8            # tongue length vs its rest mesh
SINK = 0.3          # v2 (user 2026-12-04: "keep it in his mouth ... then just change the angle"): this share of the tongue
                    # stays back INSIDE the mouth (the root slides in behind the lips), so it swings from inside the mouth
TBW, TBT = 1.1, 1.6  # width (pivot X, the cow's side) and thickness (pivot Y): broad was a flat plate - keep it narrow and thick
KMIN, KMAX = 0.8, 1.3   # v2: hardly stretches - the lick is the ANGLE changing, the head brings the mouth in


def aim_big(piv, f, target, k=1.0, tip=None, prev=None):
    sc = bpy.context.scene; sc.frame_set(int(f))
    tg = next((c for c in piv.children if c.type == "MESH" and c.name.endswith("_tongue")), None)
    if tg is not None and not tg.get("bt_sunk"):   # once: slide the tongue back along its length so its root sits inside the mouth
        tg.location = tg.location - Vector(tip) * SINK; tg["bt_sunk"] = 1
    tip = Vector(tip) * (1.0 - SINK)   # the visible tongue: lips -> tip
    r0 = Euler(piv["r0"]); S0 = Vector(piv["s0"]); S0 = Vector((S0.x * TBW, S0.y * TBT, S0.z * TB))
    P = piv.matrix_world @ piv.matrix_basis.inverted()
    W0 = P @ Matrix.LocRotScale(piv.location, r0, S0)
    t = W0.inverted() @ Vector(target)
    side2 = tip.x * tip.x + tip.y * tip.y
    kz = math.sqrt(max(0.0, t.length_squared - side2)) / max(1e-6, abs(tip.z))
    kz = max(KMIN, min(KMAX, kz))
    if k < 1.0: kz = max(0.05, kz * k)
    tipS = Vector((tip.x, tip.y, tip.z * kz))
    Q = tipS.rotation_difference(t)
    R = r0.to_matrix() @ Q.to_matrix()
    piv.rotation_euler = R.to_euler("XYZ", prev if prev is not None else r0)
    piv.scale = Vector((S0.x, S0.y, S0.z * kz))
    piv.keyframe_insert("rotation_euler", frame=f); piv.keyframe_insert("scale", frame=f)
    return kz


def big_mouth(seed, k=1.4):
    """the dark open mouth grows with the tongue (it only shows while licking)"""
    m = bpy.data.objects.get("cow%d_mouth" % seed)
    if m is not None: m.scale = m.scale * k
    return m


def aim_big2(piv, f, target, k=1.0, tip=None, prev=None):
    """aim_big with the direction solved in the pivot's ROTATED (unscaled) frame: the tongue is scaled unevenly (width,
    thickness, length), so the aim must rotate the SCALED tip onto the target - aim_big rotated the unscaled tip toward a
    target seen through the inverse scale, which skewed it (the tongue pointed back past his face)."""
    sc = bpy.context.scene; sc.frame_set(int(f))
    tg = next((c for c in piv.children if c.type == "MESH" and c.name.endswith("_tongue")), None)
    if tg is not None and not tg.get("bt_sunk"):
        tg.location = tg.location - Vector(tip) * SINK; tg["bt_sunk"] = 1
    tip = Vector(tip) * (1.0 - SINK)
    r0 = Euler(piv["r0"]); s0 = Vector(piv["s0"]); Sx, Sy, Sz = s0.x * TBW, s0.y * TBT, s0.z * TB
    P = piv.matrix_world @ piv.matrix_basis.inverted()
    tr = r0.to_matrix().inverted() @ ((P @ Matrix.Translation(piv.location)).inverted() @ Vector(target))
    side2 = (Sx * tip.x) ** 2 + (Sy * tip.y) ** 2
    kz = math.sqrt(max(0.0, tr.length_squared - side2)) / max(1e-6, abs(Sz * tip.z))
    kz = max(KMIN, min(KMAX, kz))
    if k < 1.0: kz = max(0.05, kz * k)
    v = Vector((Sx * tip.x, Sy * tip.y, Sz * kz * tip.z))
    Q = v.rotation_difference(tr)
    R = r0.to_matrix() @ Q.to_matrix()
    piv.rotation_euler = R.to_euler("XYZ", prev if prev is not None else r0)
    piv.scale = Vector((Sx, Sy, Sz * kz))
    piv.keyframe_insert("rotation_euler", frame=f); piv.keyframe_insert("scale", frame=f)
    return kz


def aim_big3(piv, f, target, k=1.0, tip=None, prev=None):
    """the same tongue (root inside the mouth, narrow and thick, hardly stretching), aimed in WORLD space: pose it at
    rest, measure where its tip points in the world, turn it by the world rotation onto the target, write that back."""
    sc = bpy.context.scene; sc.frame_set(int(f))
    tg = next((c for c in piv.children if c.type == "MESH" and c.name.endswith("_tongue")), None)
    if tg is not None and not tg.get("bt_sunk"):
        tg.location = tg.location - Vector(tip) * SINK; tg["bt_sunk"] = 1
    tipv = Vector(tip) * (1.0 - SINK)
    r0 = Euler(piv["r0"]); s0 = Vector(piv["s0"]); Sx, Sy, Sz = s0.x * TBW, s0.y * TBT, s0.z * TB
    piv.rotation_euler = r0; piv.scale = Vector((Sx, Sy, Sz)); bpy.context.view_layer.update()
    mw = piv.matrix_world.copy(); pv = mw.translation.copy()
    w_tip = mw @ tipv; d0 = w_tip - pv; d1 = Vector(target) - pv
    L1 = d0.length
    kz = max(KMIN, min(KMAX, d1.length / max(1e-6, L1)))
    if k < 1.0: kz = max(0.05, kz * k)
    Qw = d0.rotation_difference(d1)
    loc_, rot_, sc_ = mw.decompose()
    piv.matrix_world = Matrix.LocRotScale(pv, Qw @ rot_, sc_)
    e_ = piv.rotation_euler.copy()
    piv.rotation_euler = e_.to_matrix().to_euler("XYZ", prev if prev is not None else r0)
    piv.scale = Vector((Sx, Sy, Sz * kz))
    piv.keyframe_insert("rotation_euler", frame=f); piv.keyframe_insert("scale", frame=f)
    return kz
