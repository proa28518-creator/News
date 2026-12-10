"""v5 X-ray DIAGRAM painter (run with the system python -I, called by anim_r5_xray.py).
Paints one transparent PNG per X-ray frame: C1's own side silhouette as a thick bright outline on a faint fill, and only
three organs - mouth, throat tube, stomach. Salt grains go in and down, a drool drop, water pours down the throat and
fills the stomach, and the stomach (and the body outline, from the cow's own 'sag' key) swells with it.
usage: python -I r5_xray_diag.py data.json outdir"""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

D = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
PPM = D["ppm"]; X0, X1, Y0, Y1 = D["box"]
W = int(round((X1 - X0) * PPM)); H = int(round((Y1 - Y0) * PPM))
T = D["T"]; V0 = np.array(D["V0"]); V1 = np.array(D["V1"])
F_FZ, F_UNF = D["f_fz"], D["f_unf"]


def px(x, y): return ((x - X0) * PPM, (Y1 - y) * PPM)
def sm(t): t = max(0.0, min(1.0, t)); return t * t * t * (t * (t * 6 - 15) + 10)
def smooth(a, b, f): return sm((f - a) / max(1e-6, b - a))
def bump(a, b, c, f): return smooth(a, b, f) * (1 - smooth(b, c, f))


def font(sz):
    for p in ("C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


FONT = font(int(0.24 * PPM))
SS = 2   # supersample the silhouette


def silhouette(V):
    im = Image.new("L", (W * SS, H * SS), 0); dr = ImageDraw.Draw(im)
    P = [((x - X0) * PPM * SS, (Y1 - y) * PPM * SS) for x, y in V]
    for a, b, c in T:
        dr.polygon([P[a], P[b], P[c]], fill=255)
    im = im.filter(ImageFilter.GaussianBlur(1.5 * SS)).point(lambda v: 255 if v > 110 else 0)
    im = im.filter(ImageFilter.GaussianBlur(4 * SS)).point(lambda v: 255 if v > 128 else 0)   # round off the facets
    return np.asarray(im.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255.0


def catmull(P_, n_per=12):
    out = []; Q = [P_[0]] + P_ + [P_[-1]]
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = (np.array(q) for q in Q[i - 1:i + 3])
        for k in range(n_per):
            t = k / float(n_per); t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(np.array(P_[-1])); return out


class Path:
    def __init__(self, pts):
        self.P = pts; self.c = [0.0]
        for i in range(1, len(pts)): self.c.append(self.c[-1] + float(np.linalg.norm(pts[i] - pts[i - 1])))
        self.L = self.c[-1]
    def at(self, u):
        d = max(0.0, min(1.0, u)) * self.L
        for i in range(1, len(self.P)):
            if self.c[i] >= d:
                t = (d - self.c[i - 1]) / max(1e-9, self.c[i] - self.c[i - 1]); return self.P[i - 1] * (1 - t) + self.P[i] * t
        return self.P[-1]
    def seg(self, u0, u1, n=60): return [self.at(u0 + (u1 - u0) * k / n) for k in range(n + 1)]


def layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def rgba_from(mask, col, a=1.0):
    arr = np.zeros((H, W, 4), np.uint8); arr[..., 0], arr[..., 1], arr[..., 2] = col
    arr[..., 3] = np.clip(mask * 255 * a, 0, 255).astype(np.uint8); return Image.fromarray(arr, "RGBA")
def stroke(dr, pts, w, col):
    q = [px(*p) for p in pts]; wpx = max(1, int(round(w * PPM)))
    dr.line(q, fill=col, width=wpx, joint="curve")
    for e in (q[0], q[-1]): dr.ellipse([e[0] - wpx / 2, e[1] - wpx / 2, e[0] + wpx / 2, e[1] + wpx / 2], fill=col)
def disc(dr, c, r, col):
    x, y = px(*c); rp = r * PPM; dr.ellipse([x - rp, y - rp, x + rp, y + rp], fill=col)
def fade(L, a):
    if a < 0.999: L.putalpha(L.getchannel("A").point(lambda v: int(v * max(0.0, a))))
def label(img, text, at, col, a):
    if a <= 0.01: return
    L = layer(); dr = ImageDraw.Draw(L); x, y = px(*at); sw = max(2, int(0.022 * PPM))
    dr.text((x, y), text, font=FONT, fill=col + (255,), anchor="mm", stroke_width=sw, stroke_fill=(6, 22, 60, 255))
    if a < 1: L.putalpha(L.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(L)


CTRL = [np.array(p) for p in D["ctrl"]]      # entry above the mouth, mouth, neck..., chest (the stomach top is per frame)
MOUTH = np.array(D["mouth"]); TIP0 = np.array(D["tip"])
SIDE = 1.0 if D["stom0"][0] > MOUTH[0] else -1.0     # +x toward the tail on screen
rs = random.Random(11)
SALT = []
for i in range(34):
    SALT.append((108 + i * 0.5 + rs.uniform(0, 0.4), rs.uniform(-0.6, 0.6), rs.uniform(-0.85, -0.45), rs.uniform(-0.05, 0.05), rs.uniform(0.04, 0.055)))
SILC = {}
# v6 (user: "the stomach is between the legs"): the stomach sits in the cow's REAL belly - where the model's own sag key
# moves the body (the barrel between the front and back legs), its bottom just inside this frame's belly line
_dw = np.linalg.norm(V1 - V0, axis=1); _sel = _dw > 0.35 * _dw.max()
BX = float(np.sum(V0[_sel, 0] * _dw[_sel]) / np.sum(_dw[_sel]))
BSX = float(np.sqrt(np.sum(_dw[_sel] * (V0[_sel, 0] - BX) ** 2) / np.sum(_dw[_sel])))
BY0 = float(np.sum(V0[_sel, 1] * _dw[_sel]) / np.sum(_dw[_sel]))      # the belly's own height (rest)
def belly_st(V):
    """from this frame's vertices: the back line above the belly centre, and the belly's own lowest point (the sag verts)"""
    near = np.abs(V[:, 0] - BX) < 0.18
    yt = float(V[near, 1].max()); yb = float(V[_sel, 1][np.abs(V[_sel, 0] - BX) < 0.30].min())
    ry = 0.36 * (yt - yb); cy = yb + 0.16 + ry
    rx = min(1.15 * ry, 0.55)
    return BX, cy, rx, ry

for fk, fd in sorted(D["frames"].items(), key=lambda kv: int(kv[0])):
    f = int(fk)
    if "V" in fd: V = np.array(fd["V"]); key = None
    else:
        s = fd["s"]; key = round(s, 3); V = V0 + (V1 - V0) * s
    if key is not None and key in SILC: sil = SILC[key]
    else:
        sil = silhouette(V)
        if key is not None: SILC[key] = sil
    img = layer()
    # the cow: faint fill, glow, thick bright outline (outside the silhouette edge)
    img.alpha_composite(rgba_from(sil, (70, 160, 255), 0.16))
    si = Image.fromarray((sil * 255).astype(np.uint8))
    b1 = np.asarray(si.filter(ImageFilter.GaussianBlur(0.030 * PPM))).astype(np.float32) / 255.0
    b2 = np.asarray(si.filter(ImageFilter.GaussianBlur(0.075 * PPM))).astype(np.float32) / 255.0
    outside = 1.0 - sil
    img.alpha_composite(rgba_from(np.clip((b2 - 0.02) / 0.25, 0, 1) * outside, (90, 200, 255), 0.35))
    img.alpha_composite(rgba_from(np.clip((b1 - 0.06) / 0.10, 0, 1) * outside, (150, 240, 255), 1.0))
    # the stomach (this frame's centre / radii), the throat path down to its top
    cx, cy, rx, ry = belly_st(V)
    top = np.array([cx - SIDE * rx * 0.25, cy + ry * 0.92])
    path = Path(catmull(CTRL + [top]))
    u_m = path.c[12] / path.L                                     # the mouth along the path
    # throat tube: bright walls, dark inside
    tube = path.seg(u_m, 1.0)
    box = lambda r_: [px(cx - rx - r_, 0)[0], px(0, cy + ry + r_)[1], px(cx + rx + r_, 0)[0], px(0, cy - ry - r_)[1]]
    a_th = smooth(102, 111, f); a_st = smooth(109, 119, f)          # built up one at a time (9-10 f entrances)
    L = layer(); dr = ImageDraw.Draw(L)
    dr.ellipse(box(0.03), fill=(235, 250, 255, 255)); dr.ellipse(box(-0.02), fill=(8, 26, 64, 255))
    fade(L, a_st); img.alpha_composite(L)
    L = layer(); dr = ImageDraw.Draw(L)
    stroke(dr, tube, 0.15, (235, 250, 255, 255)); stroke(dr, tube, 0.095, (8, 26, 64, 255))
    fade(L, a_th); img.alpha_composite(L)
    if a_th > 0.99 and a_st > 0.99:
        L = layer(); dr = ImageDraw.Draw(L); stroke(dr, path.seg(1.0 - 0.06, 1.0, 6), 0.095, (8, 26, 64, 255)); img.alpha_composite(L)   # the tube opens into the stomach
    # the water in the stomach: a level rising 130-192, a sloshing wavy surface
    fill = 0.14 + 0.72 * smooth(130, 192, f)
    lev = cy - ry + 2 * ry * fill
    A = 0.03 + 0.04 * bump(128, 136, 190, f) + 0.02 * bump(186, 196, 214, f)
    Tl = 0.10 * math.sin(2 * math.pi * f / 30.0) + 0.18 * math.sin((f - 126) * 0.42) * bump(126, 134, 192, f)
    wl = []; n = 48
    for k in range(n + 1):
        x = cx - rx - 0.1 + (2 * rx + 0.2) * k / n; d = x - cx
        wl.append((x, lev + A * math.sin(d * 7.0 + f * 0.33) + 0.4 * A * math.sin(d * 13.0 - f * 0.55) + Tl * d))
    Wm = Image.new("L", (W, H), 0); dw = ImageDraw.Draw(Wm)
    dw.polygon([px(*p) for p in wl] + [px(cx + rx + 0.1, cy - ry - 0.2), px(cx - rx - 0.1, cy - ry - 0.2)], fill=255)
    Em = Image.new("L", (W, H), 0); ImageDraw.Draw(Em).ellipse(box(-0.02), fill=255)
    wm = np.asarray(Wm).astype(np.float32) / 255 * np.asarray(Em).astype(np.float32) / 255
    img.alpha_composite(rgba_from(wm, (30, 130, 255), 0.95 * a_st))
    L = layer(); dr = ImageDraw.Draw(L)
    q = [px(*p) for p in wl]; dr.line(q, fill=(200, 240, 255, 255), width=max(2, int(0.022 * PPM)))
    Lm = np.asarray(L.getchannel("A")).astype(np.float32) / 255 * np.asarray(Em).astype(np.float32) / 255
    img.alpha_composite(rgba_from(Lm, (200, 240, 255), a_st))
    # water pouring: from the entry above the mouth, into the mouth, down the throat (f126-190)
    uf = smooth(126, 140, f); ut = smooth(178, 190, f)
    if uf - ut > 0.01:
        L = layer(); dr = ImageDraw.Draw(L)
        stroke(dr, path.seg(ut, uf), 0.075 * (1 + 0.08 * math.sin(f * 1.3)), (40, 140, 255, 255))
        for k in range(10):
            u = ut + (uf - ut) * ((k / 10.0 + f * 0.05) % 1.0)
            disc(dr, path.at(u), 0.026, (210, 240, 255, 255))
        img.alpha_composite(L)
    # the mouth: a pink opening
    L = layer(); dr = ImageDraw.Draw(L)
    if f >= 107:
        mx_, my_ = px(*MOUTH); rr = 0.075 * PPM
        dr.ellipse([mx_ - rr * 1.2, my_ - rr * 0.8, mx_ + rr * 1.2, my_ + rr * 0.8], fill=(255, 110, 160, 255), outline=(255, 220, 235, 255), width=max(2, int(0.02 * PPM)))
    # salt: big white grains: in through the mouth, down the throat, settling (and dissolving) in the stomach
    dis = 1.0 - 0.6 * smooth(150, 186, f)
    G = layer(); dg = ImageDraw.Draw(G)
    for t0, rx_, rz_, jit, r_ in SALT:
        a_ = f - t0
        if a_ < 0: continue
        if a_ < 4: u = u_m * (a_ / 4.0) ** 1.6; p = path.at(u) + np.array([jit * (1 - u / max(1e-6, u_m)), 0.0])
        elif a_ < 16: p = path.at(u_m + (1 - u_m) * (a_ - 4) / 12.0)
        else:
            rp = np.array([cx + rx_ * rx * 0.8, cy + rz_ * ry * (1.0 - 0.3 * fill)])
            k_ = sm((a_ - 16) / 6.0); p = path.at(1.0) * (1 - k_) + rp * k_
        r2 = r_ * (dis if a_ >= 16 else 1.0)
        disc(dg, p, r2 * 1.9, (255, 255, 255, 70)); disc(dr, p, r2, (255, 255, 255, 255))
    img.alpha_composite(G.filter(ImageFilter.GaussianBlur(0.02 * PPM))); img.alpha_composite(L)
    # drool: one big drop swells under the mouth (on the chin, inside the screen), stretches, lets go and falls
    if f >= 118:
        tip = MOUTH + np.array([SIDE * 0.10, -0.09]); a_ = (f - 118) % 18
        L = layer(); dr = ImageDraw.Draw(L)
        if a_ < 10: k_ = 0.35 + 0.65 * sm(a_ / 10.0); c = tip + np.array([0, -0.10 * k_]); rr, st_ = 0.085 * k_, 1 + 0.45 * a_ / 10.0
        else: tt = a_ - 10; c = tip + np.array([0, -0.10 - 0.025 * tt * tt]); rr, st_ = 0.08, 1.3
        x, y = px(*c); rp = rr * PPM
        if a_ < 10: dr.line([px(*tip), (x, y - rp * st_ * 0.6)], fill=(170, 225, 255, 255), width=max(3, int(0.035 * PPM * k_)))
        dr.ellipse([x - rp, y - rp * st_, x + rp, y + rp * st_], fill=(150, 215, 255, 255), outline=(235, 250, 255, 255), width=max(2, int(0.018 * PPM)))
        dr.ellipse([x - rp * 0.45, y - rp * st_ * 0.55, x - rp * 0.05, y - rp * st_ * 0.15], fill=(255, 255, 255, 255))
        img.alpha_composite(L)
    img.save(os.path.join(OUT, "d_%04d.png" % f))
# the caption plates under the screen (text >= 5 % of the frame height once placed)
PF = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", 112) if os.path.exists("C:/Windows/Fonts/ariblk.ttf") else font(112)
for nm, txt, col in (("salt", "SALT", (20, 40, 90)), ("water", "WATER", (20, 110, 230)), ("80", "80 LBS", (215, 30, 30))):
    P = Image.new("RGBA", (640, 170), (0, 0, 0, 0)); dp = ImageDraw.Draw(P)
    dp.rounded_rectangle([6, 6, 633, 163], radius=34, fill=(40, 28, 14, 255))
    dp.rounded_rectangle([16, 16, 623, 153], radius=26, fill=(252, 240, 214, 255))
    dp.text((320, 88), txt, font=PF, fill=col + (255,), anchor="mm", stroke_width=4, stroke_fill=(255, 255, 255, 255))
    P.save(os.path.join(OUT, "plate_%s.png" % nm))
print("diag painted", len(D["frames"]), "frames", W, "x", H)
