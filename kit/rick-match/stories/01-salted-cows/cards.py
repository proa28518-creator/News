"""01 salted cows: paint every person card the shots need (chars/cast.py person() in the passed w10 style), one PNG per
(shot, card) + its normal map (flat_paint.normal_map) + a json with where the feet and head top are, so build_shot.py
can stand the card on the ground at the right height.
python -I cards.py [shot ...]   -> cards/s{NN}_{k}.png, _n.png, .json"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "chars")); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "kit2")))
import vec
vec.SS = 2
from vec import Canvas
import cast
from flat_paint import normal_map
from shots import SHOTS

OUT = os.path.join(HERE, "cards"); os.makedirs(OUT, exist_ok=True)
R = 230   # px per head unit (head radius); a 1080 x 1920 close-up never shows a head bigger than this

# shoulder L (-0.39, 1.18), R (0.55, 1.18); hip L (-0.2, 2.63), R (0.38, 2.63); default feet y 4.88 (head units, y down)
SL, SR = (-0.39, 1.18), (0.55, 1.18)
HL, HR = (-0.2, 2.63), (0.38, 2.63)
STAND_LEGS = [[HL, (-0.28, 3.83), (-0.34, 4.88)], [HR, (0.46, 3.83), (0.56, 4.88)]]
POSES = {
    "stand": dict(),
    "hands_hips": dict(arms=[[SL, (-1.15, 1.75), (-0.55, 2.25)], [SR, (1.3, 1.75), (0.72, 2.25)]], front=[False, False]),
    "heave": dict(arms=[[SL, (0.1, 1.55), (0.95, 1.05)], [SR, (1.25, 1.35), (1.85, 0.85)]], front=[True, False], lean=0.35,
                  legs=[[HL, (-0.55, 3.75), (-1.05, 4.82)], [HR, (0.7, 3.8), (0.95, 4.88)]], tail_swing=-0.25),
    "belly_laugh": dict(arms=[[SL, (-0.8, 1.75), (-0.05, 2.2)], [SR, (1.0, 1.75), (0.4, 2.25)]], front=[True, True], lean=-0.15),
    "laugh_point": dict(arms=[[SL, (-0.8, 1.75), (-0.05, 2.2)], [SR, (1.3, 0.95), (2.15, 0.7)]], front=[True, False], lean=-0.2),
    "slap_knee": dict(arms=[[SL, (-0.9, 1.9), (-0.55, 2.95)], [SR, (1.2, 0.6), (1.35, -0.25)]], front=[True, False],
                      legs=[[HL, (-0.75, 3.25), (-0.5, 4.88)], [HR, (0.46, 3.83), (0.56, 4.88)]], lean=-0.25),
    "point_can": dict(arms=[[SL, (-0.95, 1.7), (-0.75, 2.35)], [SR, (1.25, 0.95), (1.95, 0.45)]], front=[False, True],
                      props=[("beancan", 2.0, 0.25, 0.25, 1.0)], lean=0.25),
    "toothpick": dict(arms=[[SL, (-1.15, 1.75), (-0.55, 2.25)], [SR, (1.05, 1.75), (0.55, 0.95)]], front=[False, True]),
    "sit_wake": dict(arms=[[SL, (-1.25, 0.75), (-1.55, -0.2)], [SR, (1.35, 0.75), (1.6, -0.2)]], front=[False, False],
                     legs=[[HL, (0.75, 2.1), (1.25, 2.95)], [HR, (1.4, 2.35), (2.05, 2.95)]], lean=-0.3, hat_tilt=0.35),
    "tap_count": dict(arms=[[SL, (-1.05, 1.65), (-1.65, 2.0)], [SR, (0.95, 1.85), (0.3, 1.95)]], front=[False, True],
                      props=[("coin", 0.25, 1.75, 0, 1.0), ("coin", 0.42, 1.62, 0, 1.0)]),
    "arms_up": dict(arms=[[SL, (-1.15, 0.45), (-1.45, -0.55)], [SR, (1.3, 0.45), (1.55, -0.55)]], front=[False, False]),
    "shout_paper": dict(arms=[[SL, (-0.95, 1.7), (-0.75, 2.35)], [SR, (1.3, 0.45), (1.5, -0.6)]], front=[False, False],
                        props=[("paper", 1.5, -0.85, 0.3, 1.0)]),
    "shake_r": dict(arms=[[SL, (-0.95, 1.7), (-0.75, 2.35)], [SR, (1.15, 1.65), (1.9, 1.55)]], front=[False, True], lean=0.2,
                    props_back=[("coinbag", -0.85, 2.55, 0, 0.9)]),
    "shake_l": dict(arms=[[SL, (-1.1, 1.65), (-1.85, 1.55)], [SR, (1.0, 1.75), (0.6, 2.3)]], front=[True, False], lean=-0.2),
    "lead": dict(arms=[[SL, (-0.95, 1.6), (-1.1, 2.25)], [SR, (1.35, 0.9), (2.1, 0.55)]], front=[False, False],
                 legs=[[HL, (-0.55, 3.7), (-0.95, 4.8)], [HR, (0.75, 3.7), (1.2, 4.84)]], lean=0.2),
    "bite_coin": dict(arms=[[SL, (-0.95, 1.85), (-0.4, 2.35)], [SR, (1.05, 1.5), (0.42, 0.58)]], front=[True, True],
                      props=[("coinbag", -0.35, 2.55, 0, 0.85), ("coin", 0.36, 0.5, 0, 1.0)]),
    "droop": dict(arms=[[SL, (-0.6, 1.85), (-0.55, 2.6)], [SR, (0.75, 1.85), (0.7, 2.6)]], front=[False, False], lean=-0.1),
    "kick": dict(arms=[[SL, (-0.9, 0.45), (-0.45, -0.95)], [SR, (1.25, 1.2), (1.6, 1.75)]], front=[True, False],
                 legs=[[HL, (-0.45, 3.8), (-0.7, 4.88)], [HR, (1.15, 3.05), (2.15, 2.75)]], lean=-0.25, hat_tilt=-0.1),
    "stroll": dict(arms=[[SL, (-0.95, 1.7), (-0.6, 2.35)], [SR, (1.05, 1.75), (1.3, 2.3)]], front=[False, False],
                   legs=[[HL, (-0.5, 3.75), (-0.85, 4.84)], [HR, (0.7, 3.75), (1.05, 4.86)]], props_back=[("cane", 1.35, 3.4, 0.1, 1.0)]),
    "pour": dict(arms=[[SL, (-0.95, 1.7), (-0.75, 2.35)], [SR, (1.1, 1.3), (1.55, 1.05)]], front=[False, True], lean=0.25,
                 props=[("can", 1.95, 1.05, 0.45, 1.2)]),
    # r3 clip s01: HE pushing the big barrow toward the lens - hands low and wide on the two grips, a front-view stride
    "push_a": dict(arms=[[SL, (-1.0, 1.85), (-1.55, 2.5)], [SR, (1.15, 1.85), (1.7, 2.5)]], front=[False, False], lean=0.12,
                   legs=[[HL, (-0.42, 3.55), (-0.36, 4.5)], [HR, (0.5, 3.83), (0.6, 4.88)]], tail_swing=0.12),
    "push_b": dict(arms=[[SL, (-1.0, 1.85), (-1.55, 2.5)], [SR, (1.15, 1.85), (1.7, 2.5)]], front=[False, False], lean=0.12,
                   legs=[[HL, (-0.3, 3.83), (-0.4, 4.88)], [HR, (0.62, 3.55), (0.52, 4.5)]], tail_swing=-0.12),
    "push_pass": dict(arms=[[SL, (-1.0, 1.85), (-1.55, 2.5)], [SR, (1.15, 1.85), (1.7, 2.5)]], front=[False, False], lean=0.12),
    "tip_hat": dict(arms=[[SL, (-0.95, 1.7), (-0.75, 2.35)], [SR, (1.25, 0.55), (0.85, -1.05)]], front=[False, True], hat_tilt=0.2),
}


def paint(role, expr, pose, out, nohat=False):
    spec = cast.ROLES[role] if role in cast.ROLES else (cast.trader(int(role[1:])) if role[0] == "t" else cast.extra(int(role[1:])))
    if nohat: spec = dict(spec, hat=None)   # r3: the hat is flying through the air in this shot
    ex = cast.EXPR[expr] if isinstance(expr, str) else expr
    pz = dict(POSES[pose]); pz["face"] = ex
    if "legs" not in pz: pz["legs"] = STAND_LEGS
    W, H = int(R * 8), int(R * 9.6); ox, oy = W / 2, R * 3.2
    cv = Canvas(W, H)
    cast.person(cv, ox, oy, R, spec, pz)
    im = cv.out(); a = np.asarray(im, float)[..., 3] / 255.0
    ys, xs = np.nonzero(a > 0.05)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    m = 6; y0, x0 = max(0, y0 - m), max(0, x0 - m); y1, x1 = min(H - 1, y1 + m), min(W - 1, x1 + m)
    im = im.crop((x0, y0, x1 + 1, y1 + 1)); im.save(out)
    normal_map(np.asarray(im, float)[..., 3] / 255.0, out[:-4] + "_n.png", rad=0.08 * R)
    meta = dict(w=im.size[0], h=im.size[1], R=R, head_top=float(oy - R * 1.05 - y0), feet=float(y1 - m - y0), cx=float(ox - x0), units_top_to_feet=None)
    meta["units_top_to_feet"] = (meta["feet"] - meta["head_top"]) / R
    json.dump(meta, open(out[:-4] + ".json", "w"))
    return meta


def prop_extra(pn, kind, x, y, rot=0.0, s=1.0):
    """props the cast sheet did not have: a paper (trader waving a quote slip) and a cane"""
    ca, sa = math.cos(rot), math.sin(rot)
    def T(u, v): return (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)
    if kind == "paper":
        pm = pn.shape([T(-0.32, -0.42), T(0.3, -0.38), T(0.34, 0.4), T(-0.28, 0.44)], "#f4ecd8", lw=0.035, n=0)
        for k in range(4): pn.line([T(-0.2, -0.22 + k * 0.15), T(0.2, -0.2 + k * 0.15)], 0.025, "#6a6050", clip=pm)
    elif kind == "cane":
        pn.line([T(0, -1.6), T(0, 1.4)], 0.09, cast.INK); pn.line([T(0, -1.6), T(0, 1.4)], 0.05, "#3a2418")
        pn.ell(*T(0, -1.62), 0.1 * s, 0.08 * s, "#c8a040", lw=0.03)


_orig_prop = cast.prop


def _prop(pn, kind, x, y, rot=0.0, s=1.0):
    if kind in ("paper", "cane"): return prop_extra(pn, kind, x, y, rot, s)
    return _orig_prop(pn, kind, x, y, rot, s)


cast.prop = _prop

if __name__ == "__main__":
    want = [int(a) for a in sys.argv[1:]] or sorted(SHOTS)
    for n in want:
        for k, c in enumerate(SHOTS[n].get("cards", [])):
            p = os.path.join(OUT, "s%02d_%d.png" % (n, k))
            meta = paint(c["role"], c["expr"], c["pose"], p, nohat=c.get("nohat", False))
            print("card", n, k, c["role"], c["pose"], meta["w"], meta["h"], round(meta["units_top_to_feet"], 2), flush=True)
