"""Clip A night layer v4 (2026-12-03, user notes on r6p_clipA_v5): night3 plus ONLY these changes -
 1. no zoom-out interrupted by a cut: 1a now holds on the farmer to the cut at 9.0 s (clipA_1a_cam2.py), and this layer
    opens CLOSE on the two cows licking the salt pile, then cranes out in one eased move to the locked aerial (lands f30),
    holds the time-lapse (day -> night, the salt licked down), then one slow push (f50 -> f86) down to the dozing cowhand.
 2. c4 visibly WALKS to him during that push (its walk f45-78 is now on screen), and its step in after the knockdown
    plays a walk cycle (no sliding with frozen legs).
 3. the dusk at the cut is warmer, to sit next to 1a's sunset.
The knockdown and the licking after it are unchanged from night3 (the user approved them)."""
import os
_D = r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
_g3 = {}; exec(open(os.path.join(_D, "clipA_night3.py"), encoding="utf-8").read(), _g3)
CAM4 = '''import shotlib as _SLc, clipA_common as CA
def _t(f): return 9.0 + (f - 1) / FPS
def _fr(t): return 1 + (t - 9.0) * FPS
PATH = _SLc.EaseCam([CAMK[0], (30, CA.A_LOC, CA.A_AT, CA.A_LENS), (50, CA.A_LOC, CA.A_AT, CA.A_LENS)]
                    + [(k[0], k[1], k[2], k[3]) for k in CAMK if k[0] >= 86])
'''
INJECT = []
for a_, c_, h_ in _g3["INJECT"]:
    if a_ == 'PATH = R4.FlowCamL(CAMK)\n':
        c_ = CAM4
    if "night3: dusk -> night" in c_:
        c_ = (c_.replace('"#ffb27a"', '"#ff9a50"').replace('"#ff9040"', '"#ffa04a"').replace('"#9a6aa0"', '"#c47a5a"')
                .replace('arg("--dusk", "7.0")', 'arg("--dusk", "8.0")'))
    if "night3: c4 keeps licking his face" in c_:
        c_ = c_.replace("kt(113, D3); kt(NF + 4, D3 + 0.03)", '''kt(117, D3); kt(NF + 4, D3 + 0.03)
_ad4 = c4["arm"].animation_data; _wk = R4.cow_act("Walk")
if _wk is not None and D3 > 0.08:   # night4: the step in is a real walk (legs move), not a slide
    _sm = max(0.25, ((D3 - 0.05) / 10.0) / max(1e-3, vW)); _L = max(1.0, _wk.frame_range[1] - _wk.frame_range[0])
    _st = R4._strip(_ad4, _wk, 106, 119, 3, "n4step"); _st.scale = 1.0 / _sm; _st.repeat = max(1.0, 13.0 / (_L / _sm)); _st.blend_out = 3
    log("night4 c4 step walk strip: speed_mul %.2f" % _sm)''')
    INJECT.append((a_, c_, h_))
assert any(c_ == CAM4 for _, c_, _ in INJECT) and any("n4step" in c_ for _, c_, _ in INJECT)
