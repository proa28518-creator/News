"""r5 section XRAY helpers (anim_r5_xray.py). New file: nothing shared is edited.
- paint():   python -I r5lib_xray.py paint  -> tex/r5_xray/*.png  (X-ray frame rim + backdrop, gauge face without needle,
             needle, readouts 0..80 LBS). PIL only, outside Blender.
- Blender side (imported by the anim script): the screen-rect window mask for materials, the X-ray body material
  (edge glow + a sloshing water body below a world-space wave surface), gpu lock helpers, a copy of s3lib.bake_walk with
  an explicit phase-rate (legs paddle in the air)."""
import os, math, random, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); TEXD = os.path.join(HERE, "tex", "r5_xray")
RIM_IN = (0.10, 0.10, 0.90, 0.79)   # the rim png's clear opening (u0, v0, u1, v1) - v from the BOTTOM


# ================================================================ painting (system python)
def paint():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import numpy as np
    os.makedirs(TEXD, exist_ok=True)
    F = "C:/Windows/Fonts/"
    def font(n, s): return ImageFont.truetype(F + n, s)
    INK = (27, 22, 34, 255)

    # ---- the X-ray viewer frame: brass, painted volume (top light), rivets, a label plate on top
    W, H = 1400, 1100
    u0, v0, u1, v1 = RIM_IN
    ix0, ix1 = int(u0 * W), int(u1 * W); iy0, iy1 = int((1 - v1) * H), int((1 - v0) * H)   # opening in image px (y down)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pad = 20; R = 70
    d.rounded_rectangle([pad, pad + 60, W - pad, H - pad], radius=R, fill=INK)                    # ink outline
    d.rounded_rectangle([pad + 12, pad + 72, W - pad - 12, H - pad - 12], radius=R - 10, fill=(150, 104, 44, 255))
    # vertical gradient: lit top, deep bottom (the brass body)
    g = np.zeros((H, W, 4), np.uint8); yy = np.linspace(0, 1, H)[:, None]
    top = np.array([236, 190, 96]); bot = np.array([128, 82, 30])
    col = top * (1 - yy) + bot * yy
    g[..., :3] = np.repeat(col[:, None, :], W, 1).reshape(H, W, 3).astype(np.uint8); g[..., 3] = 255
    body = Image.fromarray(g, "RGBA")
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle([pad + 22, pad + 82, W - pad - 22, H - pad - 22], radius=R - 18, fill=255)
    im.paste(body, (0, 0), m)
    # sheen streak: a soft broad band across the top bar + a thin bright core
    sh = Image.new("L", (W, H), 0); ds = ImageDraw.Draw(sh)
    ds.rounded_rectangle([pad + 60, pad + 92, W - pad - 60, pad + 122], radius=14, fill=120)
    ds.rounded_rectangle([pad + 50, H - pad - 70, W - pad - 50, H - pad - 52], radius=8, fill=50)
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    im = Image.composite(Image.new("RGBA", (W, H), (255, 244, 205, 255)), im, sh); d = ImageDraw.Draw(im)
    # inner bevel: a dark groove + a cream bar around the opening
    d.rounded_rectangle([ix0 - 30, iy0 - 30, ix1 + 30, iy1 + 30], radius=40, fill=(96, 62, 22, 255))
    d.rounded_rectangle([ix0 - 22, iy0 - 22, ix1 + 22, iy1 + 22], radius=34, fill=(236, 214, 160, 255))
    d.rounded_rectangle([ix0 - 15, iy0 - 15, ix1 + 15, iy1 + 15], radius=28, fill=(70, 46, 20, 255))
    d.rounded_rectangle([ix0 - 6, iy0 - 6, ix1 + 6, iy1 + 6], radius=20, fill=INK)
    # rivets along the bars
    def stud(x, y, r=13):
        d.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill=(70, 44, 16, 255))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(208, 160, 74, 255))
        d.ellipse([x - r * 0.55 - 2, y - r * 0.7, x + r * 0.15, y - r * 0.05], fill=(255, 240, 196, 255))
    for k in range(9):
        x = pad + 90 + k * (W - 2 * pad - 180) / 8.0
        stud(x, (pad + 82 + iy0 - 30) / 2 + 4); stud(x, (iy1 + 30 + H - pad - 22) / 2)
    for k in range(6):
        y = iy0 + 40 + k * (iy1 - iy0 - 80) / 5.0
        stud((pad + 22 + ix0 - 30) / 2, y); stud((ix1 + 30 + W - pad - 22) / 2, y)
    # the label plate on top: "X-RAY" in red on cream, ink outline
    px0, px1 = W / 2 - 230, W / 2 + 230
    d.rounded_rectangle([px0 - 10, 4, px1 + 10, 150], radius=30, fill=INK)
    d.rounded_rectangle([px0, 14, px1, 140], radius=24, fill=(244, 230, 196, 255))
    d.rounded_rectangle([px0 + 14, 26, px1 - 14, 54], radius=12, fill=(255, 250, 232, 255))
    d.text((W / 2, 82), "X-RAY", font=font("ROCKEB.TTF", 100), fill=(196, 36, 30, 255), anchor="mm")
    stud(px0 + 34, 77, 11); stud(px1 - 34, 77, 11)
    # punch the opening
    a = np.array(im); a[iy0:iy1, ix0:ix1, 3] = 0
    hole = Image.new("L", (W, H), 255); ImageDraw.Draw(hole).rounded_rectangle([ix0, iy0, ix1, iy1], radius=16, fill=0)
    a[..., 3] = np.minimum(a[..., 3], np.array(hole))
    Image.fromarray(a, "RGBA").save(os.path.join(TEXD, "rim.png"))

    # ---- the backdrop: deep X-ray navy, a faint grid, scanline texture, glowing centre
    W2, H2 = 900, 700
    yy, xx = np.mgrid[0:H2, 0:W2]
    r = np.hypot((xx - W2 / 2) / (W2 / 2), (yy - H2 / 2) / (H2 / 2))
    base = np.stack([12 + 22 * (1 - r).clip(0), 26 + 46 * (1 - r).clip(0), 62 + 70 * (1 - r).clip(0)], -1)
    grid = ((xx % 60 < 2) | (yy % 60 < 2)).astype(float)
    base += grid[..., None] * np.array([18, 40, 60])
    base += (np.sin(yy * 0.9) * 3)[..., None]
    rng = np.random.default_rng(3); base += rng.normal(0, 3, base.shape)
    Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").save(os.path.join(TEXD, "back.png"))

    # ---- the gauge (tex_paint.gauge without the painted needle / readout)
    S = 900; c = S / 2; Rg = S * 0.47
    im = Image.new("RGB", (S, S), (40, 30, 24)); d = ImageDraw.Draw(im)
    d.ellipse([c - Rg, c - Rg, c + Rg, c + Rg], fill=(196, 150, 70)); d.ellipse([c - Rg * 0.9, c - Rg * 0.9, c + Rg * 0.9, c + Rg * 0.9], fill=(110, 80, 36))
    Rf = Rg * 0.86
    d.ellipse([c - Rf, c - Rf, c + Rf, c + Rf], fill=(238, 230, 208))
    a0, a1 = math.radians(210), math.radians(-30)
    def P(v, rr):
        aa = a0 + (a1 - a0) * v / 100; return (c + rr * math.cos(aa), c - rr * math.sin(aa))
    for v in range(0, 81):
        d.line([P(v, Rf * 0.78), P(v, Rf * 0.9)], fill=(70, 140, 200), width=9)
    for v in range(80, 101):
        d.line([P(v, Rf * 0.78), P(v, Rf * 0.9)], fill=(214, 70, 50), width=9)
    for v in range(0, 101, 5):
        big = v % 10 == 0
        d.line([P(v, Rf * (0.72 if big else 0.8)), P(v, Rf * 0.94)], fill=(26, 20, 18), width=9 if big else 4)
    fn = font("ROCKB.TTF", int(S * 0.065))
    for v in (0, 20, 40, 60, 80, 100):
        x, y = P(v, Rf * 0.58); d.text((x, y), str(v), font=fn, fill=(26, 20, 18), anchor="mm")
    d.rounded_rectangle([c - Rf * 0.4, c + Rf * 0.36, c + Rf * 0.4, c + Rf * 0.68], radius=20, fill=(26, 22, 30))
    d.text((c, c - Rf * 0.25), "WATER", font=font("GARABD.TTF", int(S * 0.07)), fill=(40, 90, 150), anchor="mm")
    gl = Image.new("L", (S, S), 0); ImageDraw.Draw(gl).ellipse([c - Rf * 0.8, c - Rf * 0.95, c + Rf * 0.25, c - Rf * 0.15], fill=60)
    gl = gl.filter(ImageFilter.GaussianBlur(S * 0.04)); im = Image.composite(Image.new("RGB", im.size, (255, 255, 255)), im, gl)
    am = Image.new("L", (S, S), 0); ImageDraw.Draw(am).ellipse([c - Rg, c - Rg, c + Rg, c + Rg], fill=255)
    ink = Image.new("RGBA", (S + 24, S + 24), (0, 0, 0, 0)); ImageDraw.Draw(ink).ellipse([0, 0, S + 23, S + 23], fill=INK)
    im = im.convert("RGBA"); im.putalpha(am); ink.alpha_composite(im, (12, 12)); ink.save(os.path.join(TEXD, "gauge_face.png"))
    # needle: pivot at the image centre, pointing UP (rotate in the card plane)
    N = 600; im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im); cn = N / 2
    d.polygon([(cn - 14, cn + 40), (cn + 14, cn + 40), (cn + 4, cn - 255), (cn - 4, cn - 255)], fill=INK)
    d.polygon([(cn - 9, cn + 34), (cn + 9, cn + 34), (cn + 2, cn - 245), (cn - 2, cn - 245)], fill=(200, 30, 26, 255))
    d.ellipse([cn - 34, cn - 34, cn + 34, cn + 34], fill=INK); d.ellipse([cn - 27, cn - 27, cn + 27, cn + 27], fill=(70, 46, 22, 255))
    d.ellipse([cn - 14, cn - 20, cn + 4, cn - 4], fill=(236, 200, 130, 255))
    im.save(os.path.join(TEXD, "needle.png"))
    # readouts: "NN LBS" amber on black (the window); 0..80 step 5
    for v in range(0, 81, 5):
        im = Image.new("RGBA", (560, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 559, 199], radius=30, fill=(26, 22, 30, 255))
        colr = (255, 222, 96, 255) if v == 80 else (232, 190, 90, 255)
        d.text((280, 104), "%d LBS" % v, font=font("ROCKEB.TTF", 120), fill=colr, anchor="mm")
        im.save(os.path.join(TEXD, "read_%02d.png" % v))
    print("painted ->", TEXD)



def paint_r6():
    """r6: the steak pile gag - steaks (dry/wet), a T-bone, a water glass (full/half/empty) and a pour stream"""
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np, random
    os.makedirs(TEXD, exist_ok=True)
    INK = (27, 22, 34, 255)
    def blob(W, H, cx, cy, rx, ry, seed, n=40, wob=0.12):
        r = random.Random(seed); ph = [r.uniform(0, 6.28) for _ in range(3)]
        pts = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + wob * (math.sin(2 * a + ph[0]) * 0.6 + math.sin(3 * a + ph[1]) * 0.3 + math.sin(5 * a + ph[2]) * 0.15)
            pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
        return pts
    def steak(seed, wet, tbone=False):
        W, H = 900, 640; S_ = 2
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        out = blob(W, H, W / 2, H / 2, W * 0.44, H * 0.40, seed)
        d.polygon(out, fill=INK)
        inner = blob(W, H, W / 2, H / 2, W * 0.42, H * 0.375, seed)
        d.polygon(inner, fill=(240, 222, 190, 255))                                   # fat rim
        meat = blob(W, H, W / 2 + 18, H / 2 + 10, W * 0.36, H * 0.31, seed + 1, wob=0.16)
        mk = Image.new("L", (W, H), 0); ImageDraw.Draw(mk).polygon(meat, fill=255)
        g = np.zeros((H, W, 4), np.uint8); yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(0, 1, W)[None, :]
        t = np.clip(0.55 * yy + 0.25 * xx, 0, 1)
        top = np.array([214, 70, 72]); bot = np.array([132, 28, 40])
        col = top[None, None, :] * (1 - t[..., None]) + bot[None, None, :] * t[..., None]
        g[..., :3] = col.astype(np.uint8); g[..., 3] = 255
        im.paste(Image.fromarray(g, "RGBA"), (0, 0), mk); d = ImageDraw.Draw(im)
        r = random.Random(seed * 7)
        for i in range(14):   # marbling squiggles
            x0 = r.uniform(W * 0.25, W * 0.72); y0 = r.uniform(H * 0.3, H * 0.72); pts = [(x0, y0)]
            for k in range(5): pts.append((pts[-1][0] + r.uniform(-30, 30), pts[-1][1] + r.uniform(-18, 18)))
            d.line(pts, fill=(246, 214, 200, 200), width=r.choice((3, 4, 6)), joint="curve")
        if tbone:
            for (x0, y0, x1, y1) in ((0.475, 0.30, 0.53, 0.80), (0.36, 0.27, 0.66, 0.34)):
                d.rounded_rectangle([W * x0, H * y0, W * x1, H * y1], radius=10, fill=INK)
                d.rounded_rectangle([W * x0 + 6, H * y0 + 6, W * x1 - 6, H * y1 - 6], radius=8, fill=(244, 236, 214, 255))
        d.line(meat + [meat[0]], fill=(96, 18, 30, 255), width=6)
        # sheen: a soft light band top-left
        sh = Image.new("L", (W, H), 0); ImageDraw.Draw(sh).ellipse([W * 0.26, H * 0.22, W * 0.56, H * 0.36], fill=90 if not wet else 170)
        sh = sh.filter(ImageFilter.GaussianBlur(18)); sh = Image.composite(sh, Image.new("L", (W, H), 0), mk)
        im = Image.composite(Image.new("RGBA", (W, H), (255, 236, 236, 255)), im, sh); d = ImageDraw.Draw(im)
        if wet:   # water beads + a wet glaze + drips off the edge
            gl = Image.new("L", (W, H), 0); ImageDraw.Draw(gl).polygon(inner, fill=28); gl = gl.filter(ImageFilter.GaussianBlur(6))
            im = Image.composite(Image.new("RGBA", (W, H), (150, 200, 255, 255)), im, gl); d = ImageDraw.Draw(im)
            for i in range(26):
                x = r.uniform(W * 0.2, W * 0.8); y = r.uniform(H * 0.2, H * 0.78); rr = r.uniform(7, 16)
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(120, 190, 255, 230), outline=INK, width=3)
                d.ellipse([x - rr * 0.5, y - rr * 0.6, x - rr * 0.05, y - rr * 0.15], fill=(255, 255, 255, 255))
            for i in range(5):
                x = r.uniform(W * 0.25, W * 0.75); y = H * 0.86 + r.uniform(-8, 4); L_ = r.uniform(30, 70)
                d.rounded_rectangle([x - 7, y, x + 7, y + L_], radius=7, fill=(120, 190, 255, 255), outline=INK, width=3)
        return im
    for i, (nm, tb) in enumerate((("steak_a", False), ("steak_b", False), ("tbone", True))):
        steak(11 + i * 5, False, tb).save(os.path.join(TEXD, nm + ".png"))
        steak(11 + i * 5, True, tb).save(os.path.join(TEXD, nm + "_wet.png"))
    # the glass: a tumbler, water level full / half / a splash
    for nm, lvl in (("glass_full", 0.86), ("glass_half", 0.45), ("glass_low", 0.12)):
        W, H = 420, 600; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        poly = [(40, 30), (W - 40, 30), (W - 80, H - 30), (80, H - 30)]
        d.polygon(poly, fill=(214, 236, 250, 110))
        yw = (H - 40) - (H - 90) * lvl
        def xat(y, side): t = (y - 30) / (H - 60); return (40 + 40 * t) if side < 0 else (W - 40 - 40 * t)
        d.polygon([(xat(yw, -1) + 6, yw), (xat(yw, 1) - 6, yw), (W - 86, H - 38), (86, H - 38)], fill=(64, 156, 240, 215))
        d.line([(xat(yw, -1) + 6, yw), (xat(yw, 1) - 6, yw)], fill=(236, 250, 255, 255), width=8)
        d.rectangle([80, H - 64, W - 80, H - 34], fill=(190, 222, 245, 200))
        d.line(poly + [poly[0]], fill=INK, width=12, joint="curve")
        d.line([(70, 60), (100, H - 70)], fill=(255, 255, 255, 230), width=14)
        d.line([(W - 92, 70), (W - 104, 200)], fill=(255, 255, 255, 160), width=8)
        im.save(os.path.join(TEXD, nm + ".png"))
    # the pour stream: a wobbly vertical ribbon (tile-free, the top at the glass lip, the bottom splashing)
    W, H = 160, 1000; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    L_, Rt = [], []
    for i in range(41):
        y = H * i / 40.0; w = 26 + 10 * (i / 40.0) + 6 * math.sin(i * 0.9); c = W / 2 + 8 * math.sin(i * 0.45)
        L_.append((c - w, y)); Rt.append((c + w, y))
    d.polygon(L_ + Rt[::-1], fill=INK)
    L2_ = [(x + 9, y) for x, y in L_]; R2_ = [(x - 9, y) for x, y in Rt]
    d.polygon(L2_ + R2_[::-1], fill=(84, 172, 248, 235))
    d.line([(x + 18, y) for x, y in L_], fill=(236, 250, 255, 255), width=8)
    im.save(os.path.join(TEXD, "stream.png"))
    print("painted r6 props in", TEXD)

PRICES_V4 = ["$1", "$2", "$5", "$10", "$20", "$50", "$99", "$250", "$999", "$2,500", "$9,999"]
def paint_v4():
    """v4: the price tag that hangs off HE's glass - a manila tag with a steak picture (tag.png) - and the price cards
    (price_00..10.png: big red numbers with a thick ink outline, so they read at phone size when they get HUGE)"""
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(TEXD, exist_ok=True)
    INK = (27, 22, 34, 255); F = "C:/Windows/Fonts/"
    W, H = 600, 900
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    poly = [(150, 14), (450, 14), (586, 150), (586, 886), (14, 886), (14, 150)]
    d.polygon(poly, fill=INK)
    inner = [(156, 30), (444, 30), (570, 156), (570, 870), (30, 870), (30, 156)]
    d.polygon(inner, fill=(236, 208, 150, 255))
    d.polygon([(30, 700), (570, 700), (570, 870), (30, 870)], fill=(226, 196, 136, 255))   # a darker lower band (paper shading)
    d.ellipse([300 - 52, 80 - 52, 300 + 52, 80 + 52], fill=INK)
    d.ellipse([300 - 42, 80 - 42, 300 + 42, 80 + 42], fill=(206, 176, 112, 255))           # the reinforcing ring
    d.ellipse([300 - 22, 80 - 22, 300 + 22, 80 + 22], fill=INK)                            # the string hole (dark: the string goes through)
    st = Image.open(os.path.join(TEXD, "steak_a.png")).convert("RGBA").resize((500, 356))
    im.alpha_composite(st, (50, 176))
    d = ImageDraw.Draw(im)
    d.line([(60, 556), (540, 556)], fill=INK, width=8)
    d.text((300, 600), "BEEF", font=ImageFont.truetype(F + "ROCKEB.TTF", 64), fill=INK, anchor="mm")
    im.save(os.path.join(TEXD, "tag.png"))
    for i, txt in enumerate(PRICES_V4):
        W, H = 1000, 360
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        fs = 230
        fn = ImageFont.truetype(F + "ROCKEB.TTF", fs)
        while d.textlength(txt, font=fn) > W - 80: fs -= 8; fn = ImageFont.truetype(F + "ROCKEB.TTF", fs)
        d.text((W / 2, H / 2), txt, font=fn, fill=(206, 28, 36, 255), anchor="mm", stroke_width=16, stroke_fill=INK)
        d.text((W / 2 - 6, H / 2 - 8), txt, font=fn, fill=(236, 60, 64, 255), anchor="mm")    # a light top edge on the red
        im.save(os.path.join(TEXD, "price_%02d.png" % i))
    print("painted v4 tag + %d prices in" % len(PRICES_V4), TEXD)

if __name__ == "__main__" and "paint4" in sys.argv:
    paint_v4(); sys.exit(0)
if __name__ == "__main__" and "paint6" in sys.argv:
    paint_r6(); sys.exit(0)
if __name__ == "__main__" and "paint" in sys.argv:
    paint(); sys.exit(0)


# ================================================================ Blender side
import bpy
from mathutils import Vector


def gpu_lock(lockdir, log=print):
    """the machine-wide mkdir lock (brief): wait, then hold"""
    t0 = time.time()
    while True:
        try:
            os.mkdir(lockdir); log("GPU lock taken after %.0fs" % (time.time() - t0)); return
        except FileExistsError:
            time.sleep(20)


def gpu_unlock(lockdir, log=print):
    try: os.rmdir(lockdir); log("GPU lock released")
    except Exception as e: log("unlock:", e)


class Rect:
    """the X-ray window in camera tangent space (x/-z, y/-z); every masked material reads these Value nodes"""
    def __init__(self):
        self.nodes = []   # [(u0, u1, v0, v1) value nodes]
        self.v = (9.0, 9.5, 9.0, 9.5)
    def set(self, u0, u1, v0, v1):
        self.v = (u0, u1, v0, v1)
        for ns in self.nodes:
            for n, x in zip(ns, self.v): n.outputs[0].default_value = x


def mask_socket(nt, R):
    """inside-the-window factor (1 inside, 0 outside) for this material's node tree"""
    N = nt.nodes; L = nt.links.new
    geo = N.new("ShaderNodeNewGeometry")
    vt = N.new("ShaderNodeVectorTransform"); vt.vector_type = "POINT"; vt.convert_from = "WORLD"; vt.convert_to = "CAMERA"
    L(geo.outputs["Position"], vt.inputs["Vector"])
    sx = N.new("ShaderNodeSeparateXYZ"); L(vt.outputs[0], sx.inputs[0])
    # Cycles camera space looks down +Z (unlike Blender's -Z object convention)
    def m(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    zz = m("MAXIMUM", sx.outputs["Z"], 1e-3)
    u = m("DIVIDE", sx.outputs["X"], zz); v = m("DIVIDE", sx.outputs["Y"], zz)
    vals = []
    for nm in ("u0", "u1", "v0", "v1"):
        n = N.new("ShaderNodeValue"); n.name = "xr_" + nm; vals.append(n)
    R.nodes.append(vals)
    for n, x in zip(vals, R.v): n.outputs[0].default_value = x
    a = m("GREATER_THAN", u, vals[0].outputs[0]); b = m("LESS_THAN", u, vals[1].outputs[0])
    c = m("GREATER_THAN", v, vals[2].outputs[0]); e = m("LESS_THAN", v, vals[3].outputs[0])
    return m("MULTIPLY", m("MULTIPLY", a, b), m("MULTIPLY", c, e))


def hole_material(m, R):
    """a copy of material m that turns transparent inside the window"""
    m2 = m.copy(); m2.name = m.name + "_xh"
    nt = m2.node_tree; out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) or next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    if not out.inputs["Surface"].is_linked: return m2
    src = out.inputs["Surface"].links[0].from_socket
    mk = mask_socket(nt, R)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mk, ms.inputs[0]); nt.links.new(src, ms.inputs[1]); nt.links.new(tr.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    try: m2.blend_method = "HASHED"
    except Exception: pass
    return m2


def xray_material(name, R, lin, water="#2a9cff", shell="#bfe6ff", water_a=0.42, shell_a=0.06, edge_a=0.85, foam_w=0.03, strength=1.6, foam_col="#f4fbff"):
    """the X-ray body: transparent, a cool glow toward the silhouette, and WATER below a world-space wave surface
    z = H + A sin(k (P.d) + ph) + T (P.d): values xw_H, xw_A, xw_ph, xw_T, xw_dx, xw_dy (direction d) set per frame"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    def val(nm, x):
        n = N.new("ShaderNodeValue"); n.name = nm; n.outputs[0].default_value = x; return n.outputs[0]
    def mth(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    geo = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sp.inputs[0])
    H, A, PH, T, DX, DY = (val("xw_" + k, x) for k, x in (("H", 0.0), ("A", 0.05), ("ph", 0.0), ("T", 0.0), ("dx", 0.0), ("dy", 1.0)))
    s = mth("ADD", mth("MULTIPLY", sp.outputs["X"], DX), mth("MULTIPLY", sp.outputs["Y"], DY))      # along the cow
    wave = mth("ADD", mth("ADD", H, mth("MULTIPLY", A, mth("SINE", mth("ADD", mth("MULTIPLY", s, 5.5), PH)))), mth("MULTIPLY", T, s))
    wave = mth("ADD", wave, mth("MULTIPLY", mth("MULTIPLY", A, 0.45), mth("SINE", mth("ADD", mth("MULTIPLY", s, 11.0), mth("MULTIPLY", PH, -1.7)))))
    dz = mth("SUBTRACT", sp.outputs["Z"], wave)
    below = mth("LESS_THAN", dz, 0.0)
    foam = mth("LESS_THAN", mth("ABSOLUTE", dz), foam_w)
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    edge = mth("POWER", lw.outputs["Facing"], 1.6)
    # colours
    def rgb(h):
        c = lin(h); return (c[0], c[1], c[2], 1.0)
    mix1 = N.new("ShaderNodeMix"); mix1.data_type = "RGBA"; L(below, mix1.inputs["Factor"])
    mix1.inputs[6].default_value = rgb(shell); mix1.inputs[7].default_value = rgb(water)
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"; L(foam, mix2.inputs["Factor"])
    L(mix1.outputs[2], mix2.inputs[6]); mix2.inputs[7].default_value = rgb(foam_col)
    em = N.new("ShaderNodeEmission"); L(mix2.outputs[2], em.inputs["Color"])
    em.inputs["Strength"].default_value = strength
    # alpha: the shell glows at the edge; the water is a solid-ish body; the foam line is bright
    a_shell = mth("ADD", mth("MULTIPLY", edge, edge_a), shell_a)
    a = mth("MAXIMUM", a_shell, mth("MULTIPLY", below, mth("ADD", water_a, mth("MULTIPLY", edge, 0.4))))
    a = mth("MAXIMUM", a, mth("MULTIPLY", foam, 0.95))
    a = mth("MULTIPLY", a, mask_socket(nt, R))
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); L(a, ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L(ms.outputs[0], out.inputs["Surface"])
    return m


def rim_material(name, R, col_hex, lin, strength=1.4, alpha=0.75, power=3.0, base=0.02):
    """a faint silhouette rim only (the cow's outline on the X-ray screen): alpha = base + alpha * facing^power, masked"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    em = N.new("ShaderNodeEmission"); c = lin(col_hex); em.inputs["Color"].default_value = (c[0], c[1], c[2], 1.0); em.inputs["Strength"].default_value = strength
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; L(lw.outputs["Facing"], pw.inputs[0]); pw.inputs[1].default_value = power
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY_ADD"; L(pw.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = alpha; mu.inputs[2].default_value = base
    mk = mask_socket(nt, R)
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; L(mu.outputs[0], m2.inputs[0]); L(mk, m2.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); L(m2.outputs[0], ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L(ms.outputs[0], out.inputs["Surface"])
    return m


def masked_emit(name, R, col_hex, lin, strength=1.5, alpha=1.0):
    """a flat emissive material visible only inside the window (bones, bubbles)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    em = N.new("ShaderNodeEmission"); c = lin(col_hex); em.inputs["Color"].default_value = (c[0], c[1], c[2], 1.0); em.inputs["Strength"].default_value = strength
    mk = mask_socket(nt, R)
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L(mk, mu.inputs[0]); mu.inputs[1].default_value = alpha
    tr = N.new("ShaderNodeBsdfTransparent"); ms = N.new("ShaderNodeMixShader"); L(mu.outputs[0], ms.inputs[0]); L(tr.outputs[0], ms.inputs[1]); L(em.outputs[0], ms.inputs[2])
    out = N.new("ShaderNodeOutputMaterial"); L(ms.outputs[0], out.inputs["Surface"])
    return m


def set_vals(m, **kw):
    for k, v in kw.items():
        n = m.node_tree.nodes.get("xw_" + k)
        if n: n.outputs[0].default_value = v


def rig_pivots(arm, R4, hc=0.9):
    """two empties above the cow's root: PIV (ground point: location + yaw) -> TILT (at hc up: pitch/roll about the body
    centre) -> the cow's own top object (unchanged local transform). Returns (piv, tilt)."""
    top = R4.top_of(arm); bpy.context.view_layer.update()
    mw = top.matrix_world.copy(); g = mw.translation.copy()
    piv = bpy.data.objects.new(arm.name + "_piv", None); bpy.context.scene.collection.objects.link(piv); piv.location = g
    tilt = bpy.data.objects.new(arm.name + "_tilt", None); bpy.context.scene.collection.objects.link(tilt)
    tilt.parent = piv; tilt.location = (0, 0, hc); tilt.rotation_mode = "XYZ"; piv.rotation_mode = "XYZ"
    bpy.context.view_layer.update()
    top.parent = tilt; top.matrix_parent_inverse = tilt.matrix_world.inverted(); top.matrix_world = mw
    bpy.context.view_layer.update()
    return piv, tilt


def bake_phase(arm, piv, tilt, track, phase_fn, act="Gallop", base_act="Idle", NF=330, R4=None, yaw0=0.0):
    """s3lib.bake_walk copy: the pivots follow track [(f, p, yaw, z, pitch, roll)] (yaw relative to the build heading yaw0)
    and the gait phase is phase_fn(f) in ACTION frames (legs driven by ground covered on the road, paddling in the air)"""
    ag, ab = R4.cow_act(act), R4.cow_act(base_act)
    af0, af1 = ag.frame_range; Lc = af1 - af0
    ad = arm.animation_data or arm.animation_data_create(); ad.action = None
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    if ab: R4._strip(ad, ab, 1, NF, 0, "base")
    tr = ad.nla_tracks.new(); st = tr.strips.new("run", 1, ag); st.repeat = max(1.0, 200.0); st.blend_in = 0; st.blend_out = 0
    st.use_animated_time = True; st.use_animated_influence = True
    pph = None; g0 = piv.location.copy()
    for f, p, y, z, pit, rol in track:
        piv.location = Vector((p.x, p.y, z)); piv.keyframe_insert("location", frame=f)
        piv.rotation_euler = (0.0, 0.0, y - yaw0); piv.keyframe_insert("rotation_euler", frame=f)
        tilt.rotation_euler = (rol, pit, 0.0); tilt.keyframe_insert("rotation_euler", frame=f)
        ph = phase_fn(f)
        if pph is not None and math.floor(ph / Lc) > math.floor(pph / Lc):
            kL = math.floor(ph / Lc) * Lc; tw = f - 1 + (kL - pph) / max(1e-6, ph - pph)
            st.strip_time = af1; st.keyframe_insert("strip_time", frame=tw - 0.002)
            st.strip_time = af0; st.keyframe_insert("strip_time", frame=tw + 0.002)
        st.strip_time = af0 + (ph % Lc); st.keyframe_insert("strip_time", frame=f)
        st.influence = 1.0; st.keyframe_insert("influence", frame=f)
        pph = ph
    try:
        for fc in st.fcurves:
            if fc.data_path == "strip_time":
                for k_ in fc.keyframe_points: k_.interpolation = "LINEAR"
    except Exception: pass
    return Lc
