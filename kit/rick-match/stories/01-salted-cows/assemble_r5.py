"""01 salted cows r5 (2026-12-02, overnight full build): join every section into the full short for review.
python -I assemble_r5.py full_r5_v1  ->  clips/full_r5_v1.mp4 (1080x1920, 24 fps, voice only, -14 LUFS). Never overwrites.
Each slot takes its newest r5 render; a slot with no r5 render yet falls back to the old r3 frames (full_v1) with a small
"PLACEHOLDER" tag so the review can tell them apart. Slot times are the voice times (frame counts below add up to 77.5 s).
Clip A (0-13.46 s) = the 1a layer (sunset, fence acting, crane to the aerial) dissolving into the night layer during the
locked time-lapse (clipA_compose.py's rule: 1a f -> t=(f-1)/24, night g -> t=9+(g-1)/24, dissolve 9.75-10.6 s)."""
import os, sys, glob, re, subprocess, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "dbg"); C = os.path.join(HERE, "clips")
NAME = sys.argv[1]; FPS = 24; W, H = 1080, 1920
OUT = os.path.join(C, NAME + ".mp4"); assert not os.path.exists(OUT), "never overwrite: " + OUT
WORK = os.path.join(C, NAME); os.makedirs(WORK, exist_ok=False)


def newest(prefix):
    ds = [d for d in glob.glob(os.path.join(D, prefix + "_v*")) if os.path.isdir(d) and re.search(r"_v(\d+)$", d)]
    return max(ds, key=lambda d: int(re.search(r"_v(\d+)$", d).group(1))) if ds else None


def frames(d, a, b):
    fs = [os.path.join(d, "f%04d.png" % f) for f in range(a, b + 1)]
    return fs if all(os.path.exists(f) for f in fs) else None


def lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def srgb(x): return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)


def clip_a(n_frames=323, d0=9.75, d1=10.6):
    A = newest("clipA_1a_r5"); N = newest("clipA_night_r5")
    if not A or not N: return None, "clipA missing (%s, %s)" % (A, N)
    tmp = os.path.join(WORK, "_clipA"); os.makedirs(tmp)
    out = []
    for k in range(n_frames):
        f = k + 1; t = k / FPS; g = int(round(FPS * (t - 9.0))) + 1
        pa = os.path.join(A, "f%04d.png" % f); pn = os.path.join(N, "f%04d.png" % g)
        if t < d0: out.append(pa); continue
        if t >= d1: out.append(pn); continue
        w = (t - d0) / (d1 - d0); w = w * w * (3 - 2 * w)
        x = lin(np.asarray(Image.open(pa).convert("RGB"), np.float32) / 255)
        y = lin(np.asarray(Image.open(pn).convert("RGB").resize(Image.open(pa).size, Image.LANCZOS), np.float32) / 255)
        p = os.path.join(tmp, "f%04d.png" % f); Image.fromarray((srgb(x * (1 - w) + y * w) * 255 + 0.5).clip(0, 255).astype(np.uint8)).save(p)
        out.append(p)
    missing = [p for p in out if not os.path.exists(p)]
    return (None, "clipA frames missing %d" % len(missing)) if missing else (out, "clipA %s + %s" % (os.path.basename(A), os.path.basename(N)))


def r5_or(prefix, n, old):
    # newest COMPLETE render wins (a builder may be mid-render on a higher _vN)
    ds = sorted([d for d in glob.glob(os.path.join(D, prefix + "_v*")) if os.path.isdir(d) and re.search(r"_v(\d+)$", d)],
                key=lambda d: -int(re.search(r"_v(\d+)$", d).group(1)))
    for d in ds:
        fs = frames(d, 1, n)
        if fs: return fs, os.path.basename(d), False
    fs = []
    for seg in old:
        fs += sorted(glob.glob(os.path.join(C, "full_v1", seg, "f[0-9][0-9][0-9][0-9].png")))
    return fs[:n], "PLACEHOLDER full_v1 " + "+".join(old), True


slots = []   # (label, frame list, placeholder?)
fa, note = clip_a(); slots.append(("A 0.00 clip A", fa or [], False)); print(note)
d = newest("r5_s2a"); slots.append(("S2a 13.46 corral", frames(d, 1, 38) if d else [], False))
d = newest("r5_s2"); slots.append(("S2 15.04 town", frames(d, 39, 113) if d else [], False))
d = newest("r5_s3"); slots.append(("S3 18.17 road", frames(d, 1, 132) if d else [], False))
slots.append(("F 23.67 gate kick", frames(os.path.join(C, "s13_r3e_v7"), 1, 61), False))
for prefix, n, old, lab in (("r5_river", 233, ["G1", "G2"], "26.21 river"), ("r5_scale", 261, ["H1", "H2"], "35.92 scale"),
                            ("r5_xray", 330, ["I", "J", "K"], "46.79 road/x-ray"), ("r5_flood", 180, ["L"], "60.54 flood"),
                            ("r5_wallst", 228, ["M", "N"], "68.04 Wall Street")):
    fs, src, ph = r5_or(prefix, n, old); slots.append(("%s (%s)" % (lab, src), fs, ph))

FONT = "C\\:/Windows/Fonts/arialbd.ttf"
parts = []; t = 0.0; rep = []
for i, (lab, fs, ph) in enumerate(slots):
    if not fs: rep.append("%-40s MISSING" % lab); continue
    lst = os.path.join(WORK, "_%02d.txt" % i)
    with open(lst, "w") as fh:
        for f in fs: fh.write("file '%s'\nduration %.6f\n" % (f.replace("\\", "/"), 1.0 / FPS))
    vf = "scale=%d:%d:flags=lanczos,fps=%d" % (W, H, FPS)
    if ph: vf += ",drawtext=fontfile='%s':text='PLACEHOLDER (old r3) - being rebuilt':x=40:y=60:fontsize=38:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12" % FONT
    out = os.path.join(WORK, "_%02d.mp4" % i)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", vf, "-frames:v", str(len(fs)),
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True)
    parts.append(out); rep.append("%-40s %4d frames at %6.2fs%s" % (lab, len(fs), t, "  [placeholder]" if ph else "")); t += len(fs) / FPS
cl = os.path.join(WORK, "_concat.txt")
with open(cl, "w") as fh:
    for p in parts: fh.write("file '%s'\n" % p.replace("\\", "/"))
silent = os.path.join(WORK, "_video.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", cl, "-c", "copy", silent], check=True)
VO = os.path.join(HERE, "audio", "vo.mp3")
subprocess.run(["ffmpeg", "-v", "error", "-i", silent, "-i", VO, "-filter_complex", "[1:a]aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
fz = subprocess.run(["ffmpeg", "-v", "info", "-i", OUT, "-vf", "freezedetect=n=0.001:d=0.2", "-map", "0:v", "-f", "null", "-"], capture_output=True, text=True).stderr
starts = re.findall(r"freeze_start: ([\d.]+)", fz)
rep.append("video %.2fs, freezes %d %s" % (t, len(starts), starts[:10]))
open(os.path.join(WORK, "_report.txt"), "w").write("\n".join(rep)); print("\n".join(rep)); print("->", OUT)
