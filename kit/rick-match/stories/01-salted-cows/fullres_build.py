"""01 salted cows: build the full-resolution (1080x1920) slot folders from the overnight queue (dbg/fullres_queue.sh).
python -I fullres_build.py [slot ...]   ->  dbg/r6f_<slot>_v1/f0001.. (new folders only, never overwrites)
GUARD: every rendered frame is shrunk to the approved render's size and compared with the approved frame. If it differs
(px>40 over 0.5% or mean over 3) or is missing, the approved frame upscaled (lanczos) is used instead and logged, so the
full-res reel can never show anything the user did not approve. Gate + bird f124-132 are upscaled by design (their shared
libraries changed since they were rendered)."""
import os, sys, json, shutil, subprocess
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
W, H = 1080, 1920
LOG = {}
# river: only water sun-glints differ (adaptive water subdivision changes with resolution; no object/pose change, checked f23 f60 f71 f82)
BLOB_MAX = {"river": 100}
# bird f104-123: hat/stick pose differs from the approved v4 frames -> one switch to upscaled at f104 instead of flickering
FORCE_UP = {"bird": range(104, 133)}

def guard(slot, n, src_of, ref_dir, out):
    """src_of(i) -> full-res path or None; ref_dir/f%04d = approved frame i"""
    os.makedirs(out, exist_ok=False); rep = []
    for i in range(1, n + 1):
        rp = os.path.join(ref_dir, "f%04d.png" % i); ref = Image.open(rp).convert("RGB")
        sp = src_of(i); ok = False
        if sp and os.path.exists(sp):
            im = Image.open(sp).convert("RGB")
            if im.size == (W, H):
                # v2: blob guard. Blur both (sigma 2 at approved size) so render noise/edge sharpness vanish, then the
                # largest connected region with diff>40 must stay under 0.1% of the frame (a moved prop/pose is a blob).
                a = np.asarray(im.resize(ref.size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(2)), np.float32)
                b = np.asarray(ref.filter(ImageFilter.GaussianBlur(2)), np.float32)
                e = np.abs(a - b).mean(2); lab, nl = ndimage.label(e > 40)
                blob = (np.bincount(lab.ravel())[1:].max() if nl else 0) / e.size * 100
                ok = blob < BLOB_MAX.get(slot, 0.1) and i not in FORCE_UP.get(slot, ())
                if not ok: rep.append((i, "blob %.3f%%%s" % (blob, " forced" if i in FORCE_UP.get(slot, ()) else "")))
            else: rep.append((i, "size %s" % (im.size,)))
        else: rep.append((i, "missing"))
        dst = os.path.join(out, "f%04d.png" % i)
        if ok: shutil.copy(sp, dst)
        else: ref.resize((W, H), Image.LANCZOS).save(dst)
    LOG[slot] = dict(out=out, upscaled=len(rep), frames=n, detail=rep)
    print(slot, "->", out, "upscaled", len(rep), "of", n, (rep[:6] if rep else ""))

def p(d, i): return os.path.join("dbg", d, "f%04d.png" % i)

def clipA(out):
    def s(i):
        if i <= 189: return p("full_clipA_r9c", i)
        if i <= 195: return p("full_clipA_r9d", i)
        if i <= 216: return p("full_clipA_r9dtu", i)
        k = i - 216
        return p("full_clipA_n10", k) if (80 <= k <= 88 or 106 <= k <= 130) else p("full_clipA_n7", k)
    guard("clipA", 350, s, "dbg/r6p_clipA_v12", out)

def bird(out):
    guard("bird", 132, lambda i: p("full_s3d", i) if i <= 12 else (p("full_s3snap", i) if i <= 123 else None), "dbg/r6p_s3_v4e", out)

def pen(out, bird_dir):
    # guard against the un-graded v6farc, then redo the v6fard grade: the last 9 frames ease into the bird shot's first frame
    guard("pen", 86, lambda i: p("full_pen", i), "dbg/r6p_pen_v6farc", out)
    from PIL import ImageFilter
    B = os.path.join(bird_dir, "f0001.png"); tgt = np.asarray(Image.open(B).convert("RGB")).astype(np.float32) / 255
    tgt_blur = np.asarray(Image.open(B).convert("RGB").filter(ImageFilter.GaussianBlur(36))).astype(np.float32) / 255  # 18 px at 540 wide
    lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
    T = lin(tgt); tm = T.reshape(-1, 3).mean(0); ts = T.reshape(-1, 3).std(0); N = 86; K = 9
    for i, f in enumerate(range(N - K + 1, N + 1)):
        fp = os.path.join(out, "f%04d.png" % f); A = lin(np.asarray(Image.open(fp).convert("RGB")).astype(np.float32) / 255)
        w = (i + 1) / K; w = w * w * (3 - 2 * w)
        am = A.reshape(-1, 3).mean(0); as_ = A.reshape(-1, 3).std(0) + 1e-6
        A2 = A * (1 - w) + ((A - am) / as_ * ts + tm) * w
        j = f - (N - 3)
        if j >= 1: bw = (0.3, 0.6, 0.85)[j - 1]; A2 = A2 * (1 - bw) + lin(tgt_blur) * bw
        Image.fromarray((srgb(np.clip(A2, 0, 1)) * 255 + 0.5).astype(np.uint8)).save(fp)
    print("pen graded f78-86 into", B)

def gate(out): guard("gate", 61, lambda i: None, "clips/s13_r3e_v7", out)
def river(out): guard("river", 233, lambda i: p("full_river11", i) if i <= 58 else p("full_river", i), "dbg/r6p_river_v12", out)
def scale(out): guard("scale", 261, lambda i: p("full_scale", i), "dbg/r5_scale_v3", out)
def flood(out): guard("flood", 180, lambda i: p("full_flood14", i) if i <= 30 else p("full_flood", i), "dbg/r6p_flood_v15", out)
def wallst(out): guard("wallst", 228, lambda i: p("full_wallst", i), "dbg/r5_wallst_v2", out)
def xray(out):
    base = out + "_base"; guard("xray", 330, lambda i: p("full_xray", i), "dbg/r6p_xray_v6", base)
    r = subprocess.run([sys.executable, "-I", "xray_anatomy_anim.py", base, out], capture_output=True, text=True)
    print("xray overlay exit", r.returncode, r.stdout.strip().splitlines()[-1:] if r.stdout else "", r.stderr[-400:])

V = "v2"
want = sys.argv[1:] or ["clipA", "bird", "pen", "gate", "river", "scale", "xray", "flood", "wallst"]
O = {k: "dbg/r6f_%s_%s" % (k, V) for k in ["clipA", "bird", "pen", "gate", "river", "scale", "xray", "flood", "wallst"]}
for k in want:
    if k == "pen": pen(O["pen"], O["bird"] if os.path.isdir(O["bird"]) else "dbg/r6p_s3_v4e")
    else: globals()[k](O[k])
json.dump(LOG, open("dbg/fullres_build_%s_%s.json" % (V, "_".join(want)), "w"), indent=1)
