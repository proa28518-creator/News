"""r6 flood face painter (plain python, outside Blender): rig/toonparts.py's `faces` runner, with ONE change for this section -
the scream mouth (mo_smile < -0.5 and mo_open > 0.5) is a big dark O with a tongue and NO teeth (chars/cast.py's mouth always
forces the top tooth tiles, which made the buyer's scream read as a grin). Everything else is cast.mouth_param unchanged.
Shared files are imported, never edited; the patch lives only in this process (and its pool workers).
  python -I r5lib_flood_faces.py faces jobs.json [-j 10]"""
import os, sys, json, math
STORY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(STORY, "rig"))
import numpy as np
import toonparts as TP      # sets up chars/ + kit2 paths, imports cast
import cast as CA

_mouth_orig = CA.mouth_param


def mouth_r6(pn, mx, my, fp, clip):
    o = max(0.0, fp.get("mo_open", 0.0)); s_ = fp.get("mo_smile", 0.0)
    if not (s_ < -0.5 and o > 0.5):
        return _mouth_orig(pn, mx, my, fp, clip)
    w = fp.get("mo_wide", 0.2); a = fp.get("mo_asym", 0.0)
    rx_ = 0.19 + 0.16 * w + 0.05 * o; ry_ = 0.13 + 0.21 * o; cy = my + 0.1
    pts = [(mx + 0.02 * a + rx_ * math.cos(t) * (1 + 0.06 * math.sin(t)), cy + ry_ * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    mm = pn.cv.shape(pn.P(pts), "#1a1524", CA.INK, pn.w(0.05), clip=clip)
    pn.eblob(mx + 0.01, cy + ry_ * 0.62, rx_ * 0.58, ry_ * 0.34, "#d84a5c", clip=mm)          # tongue at the bottom of the O
    pn.eblob(mx - rx_ * 0.35, cy - ry_ * 0.45, rx_ * 0.18, ry_ * 0.1, "#3a3346", clip=mm, opacity=0.8)   # a soft sheen in the dark
    pn.cv.stroke(pn.P(pts) + [pn.P(pts)[0]], CA.INK, pn.w(0.055))


CA.mouth_param = mouth_r6   # cast.face calls mouth_param by its module-global name


if __name__ == "__main__":
    a = sys.argv[1:]
    jobs = json.load(open(a[1])); nj = int(a[a.index("-j") + 1]) if "-j" in a else 8
    todo = []; seen = set()
    for j in jobs:
        k = (j["role"], j["key"])
        if k in seen or os.path.exists(os.path.join(TP.FACES, j["role"], j["key"] + ".png")): continue
        seen.add(k); todo.append((j["role"], j["key"], j["fp"], j.get("R", TP.R_DEF)))
    print("r6 faces to paint", len(todo), flush=True)
    from multiprocessing import Pool
    with Pool(nj) as pool:
        n = sum(pool.imap_unordered(TP._face_job, todo))
    print("faces done", n, flush=True)
