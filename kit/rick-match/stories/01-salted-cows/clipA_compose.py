"""Clip A preview (2026-12-02): 1a frames (sunset) then the same-composition dissolve into the night layer during the
locked time-lapse, then the night layer's push and hold. Opens with ~1 s of the previous clip (lead-in).
python -I clipA_compose.py --a DIR_1a --n DIR_night --out OUT.mp4 [--lead 148] [--d0 9.75] [--d1 10.6] [--end 13.458]
1a frame f is at t = (f - 1) / 24; night frame g is at t = 9 + (g - 1) / 24. Never overwrites OUT."""
import os, sys, subprocess, tempfile
import numpy as np
from PIL import Image
a = sys.argv[1:]
def arg(k, d=None): return a[a.index(k) + 1] if k in a else d
A, N, OUT = arg("--a"), arg("--n"), arg("--out")
assert not os.path.exists(OUT), "never overwrite: %s exists" % OUT
LEAD = int(arg("--lead", "148")); D0 = float(arg("--d0", "9.75")); D1 = float(arg("--d1", "10.6")); END = float(arg("--end", "13.458"))
VO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio", "vo.mp3")
def lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def srgb(x): return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
with tempfile.TemporaryDirectory() as td:
    k = 0; f = LEAD; log = []
    while True:
        t = (f - 1) / 24.0
        if t > END + 1e-6: break
        g = int(round(24 * (t - 9.0))) + 1
        pa = os.path.join(A, "f%04d.png" % f); pn = os.path.join(N, "f%04d.png" % g)
        if t < D0: im = Image.open(pa).convert("RGB"); src = "a%d" % f
        elif t >= D1: im = Image.open(pn).convert("RGB"); src = "n%d" % g
        else:
            w = (t - D0) / (D1 - D0); w = w * w * (3 - 2 * w)
            x = lin(np.asarray(Image.open(pa).convert("RGB"), np.float32) / 255); y = lin(np.asarray(Image.open(pn).convert("RGB"), np.float32) / 255)
            im = Image.fromarray((srgb(x * (1 - w) + y * w) * 255 + 0.5).clip(0, 255).astype(np.uint8)); src = "a%d+n%d w%.2f" % (f, g, w)
        im.save(os.path.join(td, "c%05d.png" % k)); log.append("%d t%.3f %s" % (k, t, src)); k += 1; f += 1
    t0 = (LEAD - 1) / 24.0
    subprocess.run(["ffmpeg", "-loglevel", "error", "-framerate", "24", "-i", os.path.join(td, "c%05d.png"), "-ss", "%.3f" % t0, "-i", VO,
                    "-map", "0:v", "-map", "1:a", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", OUT], check=True)
    print("CLIPA composed %d frames (%.2f-%.2f s) -> %s" % (k, t0, t0 + k / 24.0, OUT))
    print("\n".join(log[::12]))
