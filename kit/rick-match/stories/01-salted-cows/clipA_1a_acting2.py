"""Clip A 1a layer with the r5 acting (2026-12-02): the clip A camera inject (clipA_1a_cam.py) and the fence acting inject
(acting_1a.py: lip sync, rail grips, boots on the bottom rail, cowhands wholly behind the fence) applied together."""
import os
_H = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else r"C:\cartoon-kit\rick-match\stories\01-salted-cows"
INJECT = []
for _f in ("clipA_1a_cam2.py", "acting_1a.py"):
    _g = {}; exec(open(os.path.join(r"C:\cartoon-kit\rick-match\stories\01-salted-cows", _f), encoding="utf-8").read(), _g); INJECT += _g["INJECT"]
