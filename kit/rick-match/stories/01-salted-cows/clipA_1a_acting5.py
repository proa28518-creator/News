"""Clip A 1a layer, acting v5 (2026-12-04) = acting4 with ONLY the user's note on opening v8 for this layer:
"the tongue when he's licking the farmer doesn't look very good. It looks kind of weird."
 - the tongue was a 2.3x-stretched thin needle; now it is a broad cartoon tongue 1.5x its rest size, stretching ~1x, never
   thinned (bigtongue.aim_big), with a bigger dark open mouth;
 - each stroke is a full lap UP the hand (from under the hand to over its top), with the head lifting into it.
Everything else (camera, hands, piles, timing) is acting4."""
import os
_D = r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
_g = {}; exec(open(os.path.join(_D, "clipA_1a_acting4.py"), encoding="utf-8").read(), _g)
INJECT = []
_hit = {"path": 0, "aim": 0, "bob": 0}
for a_, c_, h_ in _g["INJECT"]:
    if "r8: the mob cows' old coat licks" in c_:
        n0 = c_
        c_ = c_.replace("P_ = H_ + X_ * (sg_ * HR8 * 0.45 * (1 - 2 * u_)) + Y_ * (HR8 * (-0.65 + 1.3 * u_))",
                        "P_ = H_ + X_ * (sg_ * HR8 * 0.35 * (1 - 2 * u_)) + Y_ * (HR8 * (-1.15 + 2.1 * u_))   # v5: a full lap, under the hand -> over its top")
        _hit["path"] += c_ != n0; n0 = c_
        c_ = c_.replace("R4.aim_key = _AIMK8\n", "import bigtongue as _BT; R4.aim_key = _BT.aim_big   # v5: a broad tongue, not a needle\n")
        _hit["aim"] += c_ != n0; n0 = c_
        c_ = c_.replace("kh8(a8 - 1, -0.035); kh8(a8 + 3, 0.015)", "kh8(a8 - 1, -0.05); kh8(a8 + 4, 0.04)   # v5: the head lifts into each lap")
        _hit["bob"] += c_ != n0
    INJECT.append((a_, c_, h_))
assert all(v == 1 for v in _hit.values()), _hit
