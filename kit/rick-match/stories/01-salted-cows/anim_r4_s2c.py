"""01 salted cows r4 - SECTION 2, the CORRAL render: S2 frames 1-38 (night), the continuation of 1b (shot C).
anim_r4_ranch.py / s1b_c_stage.py are NOT edited: this script reads anim_r4_ranch.py, patches the source in memory and execs it,
so 1b's set, light, H, c4, the herd, the hat's launch and the camera's last key are whatever 1b's code is NOW (re-run after a 1b
change and S2 re-syncs). Patches:
  - NF += 38 (ranch frames 108-145 = S2 f1-38), so every 1b act (licks, alive nods, breathing) simply carries on
  - PATH = 1b's FlowCamL for f <= 107, then the S2 path (s2lib.s2_path, town coords) minus D: f0 = 1b's last key, v0 carried
  - after the stage: H's look-up / squint / scoot (2 rail grips) / arms up / THE HAT LANDS / brim push + grin; the hat's flight
    continues 1b's ballistics (same vz, gravity, drift) and its spin slows into the landing; c4's happy hop + silent moo;
    the night wisps rush (time-lapse) from S2 f14; DOF opens up for the crane; the camera-only cloud bank f30-38
  - the render loop writes S2 numbering (ranch f107 -> f0000 for the seam check, f108 -> f0001 ...)
blender -b --factory-startup -P anim_r4_s2c.py -- --out DIR [--samples 8] [--pct 30] [--frames 0-38 | 1,12,24]"""
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
a0 = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def _arg(k, d=None): return a0[a0.index(k) + 1] if k in a0 else d
S2N = 38
fr = _arg("--frames", "0-%d" % S2N)
SF = [f for part in fr.split(",") for f in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else [int(part)])]
OUT2 = os.path.abspath(_arg("--out", os.path.join(HERE, "dbg", "r4_s2_corral")))
# the ranch's own args: shot C, its frame list in ranch numbering, our sampling; the stage's per-frame checks are skipped
keep = []
for k in ("--samples", "--pct"):
    if k in a0: keep += [k, a0[a0.index(k) + 1]]
extra = [x for x in a0 if x.startswith("--s1b:")]   # pass-through stage flags as --s1b:--flag
sys.argv = [sys.argv[0], "--"] + ["--shot", "C", "--out", OUT2, "--frames", ",".join(str(107 + s) for s in SF), "--nocheck"] + keep + [x[6:] for x in extra]

src = open(os.path.join(HERE, "anim_r4_ranch.py"), encoding="utf-8").read()
def patch(old, new, count=1):
    global src
    if src.count(old) < 1: raise RuntimeError("anim_r4_ranch.py changed - patch anchor not found: %r" % old[:70])
    src = src.replace(old, new, count)
patch('NF = int(round((CFG["t1"] - CFG["t0"]) * FPS))', 'NF = int(round((CFG["t1"] - CFG["t0"]) * FPS)); NF_B = NF; NF = NF_B + %d' % S2N)
patch("PATH.key_camera(cam, range(1, NF + 1))", """import s2lib as L2
PATH_B = PATH
class _S2Corral:
    \"\"\"1b's PATH to f107, then S2 (town coordinates) shifted back by D into the corral\"\"\"
    def __init__(self): self.p2, self.info = L2.s2_path(HERE)
    def at(self, f):
        if f <= NF_B: return PATH_B.at(f)
        l_, a_, n_ = self.p2.at(f - NF_B); return l_ - L2.D, a_ - L2.D, n_
    def key_camera(self, cam, frames):
        cam.rotation_mode = "QUATERNION"
        for f in frames:
            l_, a_, n_ = self.at(f); cam.location = l_; cam.rotation_quaternion = (a_ - l_).to_track_quat("-Z", "Y"); cam.data.lens = n_
            cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f); cam.data.keyframe_insert("lens", frame=f)
PATH = _S2Corral(); print("S2 corral path, 1b last key", PATH.info, flush=True)
PATH.key_camera(cam, range(1, NF + 1))""")
patch('    exec(compile(open(os.path.join(HERE, "s1b_c_stage.py"), encoding="utf-8").read(), "s1b_c_stage.py", "exec"))',
      '    exec(compile(open(os.path.join(HERE, "s1b_c_stage.py"), encoding="utf-8").read(), "s1b_c_stage.py", "exec"))\n'
      '    exec(compile(open(os.path.join(HERE, "s2c_inject.py"), encoding="utf-8").read(), "s2c_inject.py", "exec"))')
i = src.index("# ---------------------------------------------------------------- render:")
src = src[:i] + 'exec(compile(open(os.path.join(HERE, "s2c_render.py"), encoding="utf-8").read(), "s2c_render.py", "exec"))\n'
g = dict(__name__="__main__", __file__=os.path.join(HERE, "anim_r4_ranch.py"))
exec(compile(src, "anim_r4_ranch.py[s2c]", "exec"), g)
