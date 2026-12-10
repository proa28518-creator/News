"""01 salted cows - SECTION 2a (ACTING_PLAN_V1 s2, 2026-12-01): the CORRAL half of S2, S2 frames 1-38 (VO 13.46-15.04 s),
continuing 1b v5 with no cut. anim_r4_s1b3.py is NOT edited: this script reads it, patches the source in memory and execs it,
so 1b's set, light, H (hand3), c4, the lickers, the herd and the hat's flight are exactly 1b v5's (S2 f0 = 1b f107).
  s1-8   hand3, still on his butt, spots his hat on the ground to his left and butt-scoots twice to it (c4 follows, two steps)
  s8-13  grabs it, swings it up over his head (one spin) and SLAPS it on - crooked
  s13-15 a smug little nod;  s16-21 c4 stretches its neck and licks the top of the hat - he flinches, the hat goes more crooked
  s22-38 he glares up at the cow and shakes his fist; c4 bobs, pleased.  The camera cranes up and back from s17 (night clouds
         race across, time-lapse), over the pen, into the camera-only cloud bank (full s35-40) - the town render joins at s38
blender -b --factory-startup -P anim_r4_s2a.py -- --out DIR [--samples 8] [--pct 30] [--frames 0-38 | 1,13,20] [--dry]"""
import bpy, os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
a0 = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def _arg(k, d=None): return a0[a0.index(k) + 1] if k in a0 else d
S2N = 38
_fr = _arg("--frames", "0-%d" % S2N)
S2FRAMES = [f for part in _fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
S2OUT = os.path.abspath(_arg("--out", os.path.join(HERE, "dbg", "r4_s2a")))
S2DRY = "--dry" in a0
keep = []
for k_ in ("--samples", "--pct"):
    if k_ in a0: keep += [k_, a0[a0.index(k_) + 1]]
sys.argv = [sys.argv[0], "--"] + ["--out", S2OUT] + keep

src = open(os.path.join(HERE, "anim_r4_s1b3.py"), encoding="utf-8").read()
def patch(old, new, count=1):
    global src
    if src.count(old) != count: raise RuntimeError("anim_r4_s1b3.py changed - anchor found %d times: %r" % (src.count(old), old[:80]))
    src = src.replace(old, new)

# ---- timeline: NF stays 1b's 107 for everything 1b computes; NT = the S2 end
patch('NF = int(round((CFG["t1"] - CFG["t0"]) * FPS))', 'NF = int(round((CFG["t1"] - CFG["t0"]) * FPS)); NB = NF; NT = NF + %d' % S2N)

# ---- camera: 1b's FlowCamL unchanged to f107, then the S2 crane (S2Path, f107's velocity carried in - no seam stall)
patch("PATH = R4.FlowCamL(CAMK)\nPATH.key_camera(cam, range(1, NF + 1))", '''PATH_B = R4.FlowCamL(CAMK)
import s2lib as L2
_l1, _a1, _n1 = PATH_B.at(NB); _l0, _a0, _n0 = PATH_B.at(NB - 0.02)
_V0 = ((_l1 - _l0) / 0.02, (_a1 - _a0) / 0.02); _LV0 = (_n1 - _n0) / 0.02
def ckw(s, l, at, n): return (NB + s, Vector((l[0], l[1], gz(l[0], l[1]) + l[2])), Vector((at[0], at[1], gz(at[0], at[1]) + at[2])), n)
S2CAMK = [(NB, _l1, _a1, _n1),
          ckw(9, (HXx - 0.64, -1.55, 1.44), (HXx - 0.72, HYy, 0.80), 26.8),     # drifts left with his scoot
          ckw(14, (HXx - 0.70, -1.72, 1.50), (HXx - 0.60, HYy, 0.92), 26.4),    # the slap: a touch wider, c4's head in
          ckw(20, (HXx - 0.58, -2.35, 2.05), (HXx - 0.40, HYy + 0.8, 0.82), 26.0),   # the lick: the crane starts up and back
          ckw(27, (HXx - 0.30, -3.45, 3.45), (HXx + 0.05, 5.5, 0.50), 25.0),    # "tomorrow": the pen opens up below
          ckw(33, (HXx - 0.12, -4.55, 4.85), (HXx + 0.45, 10.0, 0.40), 24.5),
          ckw(38, (HXx + 0.05, -5.25, 5.70), (HXx + 0.80, 13.5, 0.40), 24.5),   # into the cloud bank
          ckw(44, (HXx + 0.20, -5.75, 6.30), (HXx + 1.10, 16.0, 0.40), 24.5)]
PATH_S = L2.S2Path(S2CAMK, _V0, _LV0)
class _S2CamPath:
    def at(self, f): return PATH_B.at(f) if f <= NB else PATH_S.at(f)
    def key_camera(self, cam, frames):
        cam.rotation_mode = "QUATERNION"
        for f in frames:
            l_, a_, n_ = self.at(f); cam.location = l_; cam.rotation_quaternion = (a_ - l_).to_track_quat("-Z", "Y"); cam.data.lens = n_
            cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
PATH = _S2CamPath()
PATH.key_camera(cam, range(1, NT + 1))''')

# ---- H's S2 acting: keyed AFTER 1b's keys, every touched channel anchored at f107 first (1b's frames stay identical)
patch("FR = list(range(1, NF + 1)); H.solve(FR)", 'exec(compile(open(os.path.join(HERE, "s2a_hand3.py"), encoding="utf-8").read(), "s2a_hand3.py", "exec"))\nFR = list(range(1, NT + 1)); H.solve(FR)')
# ---- c4: cow_run's strips + keys run to the S2 end; its lunge keys are deleted to there
patch("NF=NF + 4, speed_mul=SPD)", "NF=NT + 4, speed_mul=SPD)")
patch("for f_ in range(82, NF + 6):", "for f_ in range(82, NT + 6):")
patch('log("c4 face strokes", S1, S2)', 'log("c4 face strokes", S1, S2)\nexec(compile(open(os.path.join(HERE, "s2a_c4.py"), encoding="utf-8").read(), "s2a_c4.py", "exec"))')
# ---- the pile lickers lick on (same grammar, same contact test)
patch("R4.lick(c[\"piv\"], 3, NF + 6,", "R4.lick(c[\"piv\"], 3, NT + 6,")
patch("for f in range(1, NF + 1):\n    sc.frame_set(f)\n    for c in COWS.values():", "for f in range(1, NT + 1):\n    sc.frame_set(f)\n    for c in COWS.values():")
patch("p = MZ[nm].get(int(min(max(f, 1), NF)))", "p = MZ[nm].get(int(min(max(f, 1), NT)))")
patch("for f_ in (80, 92, 100, NF):", "for f_ in (80, 92, 100, NF, NB + 14, NB + 20):")
# ---- the rest (hat carry, night wisps, cloud bank, checks, render) replaces 1b's checks + render
i = src.index("# ---- checks: camera clearance to the hero cows, c4 vs him")
src = src[:i] + 'exec(compile(open(os.path.join(HERE, "s2a_tail.py"), encoding="utf-8").read(), "s2a_tail.py", "exec"))\n'
g = dict(__name__="__main__", __file__=os.path.join(HERE, "anim_r4_s1b3.py"), S2FRAMES=S2FRAMES, S2OUT=S2OUT, S2DRY=S2DRY, S2N=S2N)
exec(compile(src, "anim_r4_s1b3.py[s2a]", "exec"), g)
