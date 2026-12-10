"""01 salted cows: join the sections into the full short and mix the sound.
python -I assemble_full.py full_v1  ->  clips/full_v1.mp4 (1080x1920, 24 fps, voice + SFX, -14 LUFS)
Video: s01 v9 (0-5.0 s) + B..E + s13 v7 frames 1-61 (23.67-26.2 s) + G1..N, each scaled to 1080x1920 and joined (the joins
sit inside whip-pans, no cuts). Audio: the voice from 0.0, meme SFX at audio/sfx_cues.json times, a quiet whoosh on each join."""
import os, sys, json, subprocess, glob, re
HERE = os.path.dirname(os.path.abspath(__file__)); NAME = sys.argv[1] if len(sys.argv) > 1 else "full_v1"
C = os.path.join(HERE, "clips"); D = os.path.join(C, NAME); FPS = 24
LIB = os.path.abspath(os.path.join(HERE, "..", "..", "..", "sfx_library"))
SEGS = [("A", os.path.join(C, "s01_r3e_v9"), 1, 120)] + [(s, os.path.join(D, s), None, None) for s in ("B", "C", "D", "E")] + \
       [("F", os.path.join(C, "s13_r3e_v7"), 1, 61)] + [(s, os.path.join(D, s), None, None) for s in ("G1", "G2", "H1", "H2", "I", "J", "K", "L", "M", "N")]
def run(cmd): print(" ".join(cmd[:6]), "..."); subprocess.run(cmd, check=True)
parts = []; t = 0.0; joins = []; report = []
for name, d, a, b in SEGS:
    fs = sorted(glob.glob(os.path.join(d, "f[0-9][0-9][0-9][0-9].png")))
    if a: fs = [f for f in fs if a <= int(re.findall(r"f(\d+)\.png", f)[0]) <= b]
    if not fs: report.append("%s MISSING" % name); continue
    lst = os.path.join(D, "_%s.txt" % name)
    with open(lst, "w") as fh:
        for f in fs: fh.write("file '%s'\nduration %.6f\n" % (f.replace("\\", "/"), 1.0 / FPS))
    out = os.path.join(D, "_%s.mp4" % name)
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "scale=1080:1920:flags=lanczos,fps=%d" % FPS,
         "-frames:v", str(len(fs)), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", out])
    parts.append(out); report.append("%s %d frames at %.2fs" % (name, len(fs), t))
    if t > 0: joins.append(t)
    t += len(fs) / FPS
cl = os.path.join(D, "_concat.txt")
with open(cl, "w") as fh:
    for p in parts: fh.write("file '%s'\n" % p.replace("\\", "/"))
silent = os.path.join(D, "_video.mp4")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", cl, "-c", "copy", silent])
# ---- sound
cues = json.load(open(os.path.join(HERE, "audio", "sfx_cues.json")))
ins = ["-i", os.path.join(HERE, "audio", "vo.mp3")]; fl = ["[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=0dB[v]"]; mix = ["[v]"]
k = 1
for c in cues["cues"] + [dict(cues["whoosh"], t=j - 0.25) for j in joins]:
    ins += ["-i", os.path.join(LIB, c["file"])]
    ms = int(max(0.0, c["t"]) * 1000)
    fl.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:%.2f,afade=t=out:st=%.2f:d=0.15,volume=%ddB,adelay=%d|%d[s%d]" % (k + 1, c["trim"], max(0.0, c["trim"] - 0.15), c["gain"], ms, ms, k))
    mix.append("[s%d]" % k); k += 1
fl.append("%samix=inputs=%d:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11[out]" % ("".join(mix), len(mix)))
final = os.path.join(C, NAME + ".mp4")
run(["ffmpeg", "-v", "error", "-y", "-i", silent] + ins + ["-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final])
fz = subprocess.run(["ffmpeg", "-v", "info", "-i", final, "-vf", "freezedetect=n=0.001:d=0.25", "-f", "null", "-"], capture_output=True, text=True).stderr
report.append("video %.2fs, joins %d, freezes %d" % (t, len(joins), fz.count("freeze_start")))
open(os.path.join(D, "_report.txt"), "w").write("\n".join(report)); print("\n".join(report))
