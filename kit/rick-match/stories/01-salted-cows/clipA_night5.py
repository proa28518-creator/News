"""Clip A night layer v5 (2026-12-04) = night4 with ONLY the user's note on opening v8 for this layer:
"the tongue when he's licking the cowhand that's knocked over looks kind of weird too."
 - every c4 lick uses the broad cartoon tongue (bigtongue.aim_big: 1.5x its rest size, stretching ~1x, never a needle)
   with a bigger dark open mouth;
 - after the knockdown c4 steps in close enough that the tongue reaches his face (the old solve stopped its mouth 35 cm
   short, so the tongue was a smear under his chin): the step search now goes to 0.85 m."""
import os
_D = r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
_g = {}; exec(open(os.path.join(_D, "clipA_night4.py"), encoding="utf-8").read(), _g)
INJECT = []
_n = 0
for a_, c_, h_ in _g["INJECT"]:
    if "night3: c4 keeps licking his face" in c_:
        c2 = c_.replace("for d_ in (0.05, 0.15, 0.25, 0.35, 0.45):", "for d_ in (0.05, 0.15, 0.25, 0.35, 0.45, 0.55):")
        _n += c2 != c_; c_ = c2
        c3 = c_.replace("kt(117, D3); kt(NF + 4, D3 + 0.03)", "kt(111, D3); kt(NF + 4, D3 + 0.03)").replace('_R4s = None', '_R4s = None')
        c3 = c3.replace('R4._strip(_ad4, _wk, 106, 119, 3, "n4step")', 'R4._strip(_ad4, _wk, 103, 113, 3, "n4step")').replace("13.0 / (_L / _sm)", "10.0 / (_L / _sm)")
        _n += 10 * (c3.count("kt(111, D3)") + c3.count("103, 113, 3")); c_ = c3
        c4_ = c_.replace("_, D3, PL3, MISS3, PU3 = best\n", "_, D3, PL3, MISS3, PU3 = best\nPL3 += 0.06   # night5 (user: head up a little so he can lick his face)\n")
        _n += 100 * (c4_ != c_); c_ = c4_
    INJECT.append((a_, c_, h_))
assert _n == 121, _n
INJECT.append(('tip4 = R4.tongue_tip_rest(c4["piv"], c4["tg"])\n',
               'import bigtongue as _BT; _BT.TB = 1.3; _BT.SINK = 0.2; R4.aim_key = _BT.aim_big3   # night5: broad tongue\n', "after"))
