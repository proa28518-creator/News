"""Compare frames from the normal run with frames from the shot file (2026-12-02).
python -I shot_compare.py <ref_dir> <shot_dir> <out.jpg> f0020 f0060 ...
Prints per frame: max and mean absolute difference (0-255) and the share of pixels that differ by more than 2.
Writes a sheet: normal run | from shot file | difference x10."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
ref, shot, out = sys.argv[1:4]; names = sys.argv[4:]
rows = []
for nm in names:
    A = np.asarray(Image.open(os.path.join(ref, nm + ".png")).convert("RGB")).astype(np.int16)
    B = np.asarray(Image.open(os.path.join(shot, nm + ".png")).convert("RGB")).astype(np.int16)
    D = np.abs(A - B); px = (D.max(axis=2) > 2).mean() * 100
    print("%s  max %d  mean %.3f  pixels >2: %.3f%%" % (nm, D.max(), D.mean(), px))
    dv = np.clip(D * 10, 0, 255).astype(np.uint8)
    ims = [Image.fromarray(A.astype(np.uint8)), Image.fromarray(B.astype(np.uint8)), Image.fromarray(dv)]
    w, h = ims[0].size; r = Image.new("RGB", (w * 3, h + 30), "white"); d = ImageDraw.Draw(r)
    for i, (im, lab) in enumerate(zip(ims, ("normal run", "from shot file", "difference x10 (black = identical)"))):
        r.paste(im, (i * w, 30)); d.text((i * w + 8, 8), "%s  %s%s" % (nm, lab, "  max %d" % D.max() if i == 2 else ""), fill="black")
    rows.append(r)
o = Image.new("RGB", (rows[0].width, sum(r.height for r in rows)), "white"); y = 0
for r in rows: o.paste(r, (0, y)); y += r.height
o.save(out, quality=90); print("sheet", out, o.size)
