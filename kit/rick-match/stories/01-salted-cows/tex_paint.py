"""01 salted cows: painted textures for the sets (signs, dial, gauge, certificates, quote board), PIL only.
Hand-painted look: warm paper/wood ground, slightly uneven letter ink, worn edges, no clean vector feel.
python -I tex_paint.py  -> tex/*.png"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex"); os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/"
def font(n, s): return ImageFont.truetype(F + n, s)


def grain(w, h, seed, base, var=18, streak=True):
    r = np.random.default_rng(seed)
    a = r.normal(0, 1, (h // 4 + 1, w // 4 + 1))
    im = Image.fromarray(((a - a.min()) / (np.ptp(a) + 1e-6) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    n = np.asarray(im, float) / 255 - 0.5
    if streak:   # wood grain: long horizontal streaks
        s = r.normal(0, 1, (h, 1)) * 0.5 + np.sin(np.linspace(0, 40, h))[:, None] * 0.15
        n = n * 0.5 + np.repeat(s, w, 1) * 0.5
    b = np.array(base, float)[None, None, :]
    arr = np.clip(b + n[..., None] * var * 2, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def worn(im, seed, amt=0.25):
    """paint wear: speckles of the ground showing through the ink and rubbed corners"""
    r = np.random.default_rng(seed); w, h = im.size
    m = r.random((h // 3 + 1, w // 3 + 1)) < amt * 0.08
    mk = Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.NEAREST).filter(ImageFilter.GaussianBlur(1.2))
    return mk


def text_c(d, xy, s, f, fill, spacing=0):
    x, y = xy
    if spacing:
        widths = [d.textlength(ch, font=f) + spacing for ch in s]; tw = sum(widths) - spacing; cx = x - tw / 2
        for ch, wd in zip(s, widths):
            d.text((cx, y), ch, font=f, fill=fill, anchor="lm"); cx += wd
    else:
        d.text((x, y), s, font=f, fill=fill, anchor="mm")


def painted_board(w, h, seed, wood, paint, lines, border=None, out=None):
    """a painted wooden sign: plank ground (3 boards), a painted panel, wood-type letters, wear"""
    im = grain(w, h, seed, wood, 22); d = ImageDraw.Draw(im)
    nb = 3
    for k in range(1, nb): d.line([(0, h * k / nb), (w, h * k / nb + random.Random(seed + k).uniform(-3, 3))], fill=tuple(int(c * 0.45) for c in wood), width=4)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    m = int(min(w, h) * 0.06)
    ld.rounded_rectangle([m, m, w - m, h - m], radius=m // 2, fill=paint + (235,))
    if border: ld.rounded_rectangle([m * 1.7, m * 1.7, w - m * 1.7, h - m * 1.7], radius=m // 3, outline=border + (255,), width=max(3, m // 5))
    for (txt, fn, sz, col, yy, sp) in lines:
        text_c(ld, (w / 2, h * yy), txt, font(fn, sz), col + (255,), spacing=sp)
    wm = worn(lay, seed + 9, 0.6)
    a = np.asarray(lay.split()[3], float) * (1 - np.asarray(wm, float) / 255 * 0.85)
    lay.putalpha(Image.fromarray(a.astype(np.uint8)))
    im = im.convert("RGBA"); im.alpha_composite(lay)
    # grime toward the edges
    g = Image.new("L", (w, h), 0); gd = ImageDraw.Draw(g); gd.rectangle([w * 0.04, h * 0.06, w * 0.96, h * 0.94], fill=255)
    g = g.filter(ImageFilter.GaussianBlur(min(w, h) * 0.08))
    dark = Image.new("RGBA", (w, h), (30, 20, 12, 255)); im = Image.composite(im, Image.blend(im, dark, 0.45), g)
    im.convert("RGB").save(os.path.join(OUT, out)); print("wrote", out)


def dial(out, size=1400, needle=None):
    """the market scale's round dial: cream enamel face, 0-2000 LBS, a red line at 1200 (the buyer's mark)"""
    im = Image.new("RGB", (size, size), (40, 30, 24)); d = ImageDraw.Draw(im); c = size / 2
    R = size * 0.47
    d.ellipse([c - R, c - R, c + R, c + R], fill=(176, 134, 64))   # brass bezel
    d.ellipse([c - R * 0.93, c - R * 0.93, c + R * 0.93, c + R * 0.93], fill=(96, 70, 34))
    Rf = R * 0.9
    face = grain(size, size, 4, (238, 226, 198), 10, streak=False); fm = Image.new("L", (size, size), 0)
    ImageDraw.Draw(fm).ellipse([c - Rf, c - Rf, c + Rf, c + Rf], fill=255); im.paste(face, (0, 0), fm)
    a0, a1 = math.radians(225), math.radians(-45)   # 0 at lower left, sweep clockwise to lower right
    def P(v, r):
        a = a0 + (a1 - a0) * v / 2000; return (c + r * math.cos(a), c - r * math.sin(a))
    # the buyer's red line
    for v in range(1180, 1221, 2):
        d.line([P(v, Rf * 0.62), P(v, Rf * 0.96)], fill=(196, 30, 26), width=3)
    for v in range(0, 2001, 20):
        big = v % 200 == 0; mid = v % 100 == 0
        d.line([P(v, Rf * (0.8 if big else 0.86 if mid else 0.9)), P(v, Rf * 0.96)], fill=(26, 20, 18), width=8 if big else 5 if mid else 3)
    fn = font("ROCKB.TTF", int(size * 0.05))
    for v in range(0, 2001, 200):
        x, y = P(v, Rf * 0.68); d.text((x, y), str(v), font=fn, fill=(26, 20, 18), anchor="mm")
    d.text((c, c + Rf * 0.36), "LBS", font=font("ROCKEB.TTF", int(size * 0.075)), fill=(26, 20, 18), anchor="mm")
    d.text((c, c - Rf * 0.34), "U.S. STANDARD", font=font("GARABD.TTF", int(size * 0.04)), fill=(80, 60, 40), anchor="mm")
    d.text((c, c - Rf * 0.25), "STOCK SCALE", font=font("GARABD.TTF", int(size * 0.032)), fill=(80, 60, 40), anchor="mm")
    # glass glare
    gl = Image.new("L", (size, size), 0); ImageDraw.Draw(gl).ellipse([c - Rf * 0.8, c - Rf * 0.95, c + Rf * 0.3, c - Rf * 0.1], fill=60)
    gl = gl.filter(ImageFilter.GaussianBlur(size * 0.04)); im = Image.composite(Image.new("RGB", im.size, (255, 255, 255)), im, gl)
    im.save(os.path.join(OUT, out)); print("wrote", out)


def gauge(out, size=1000):
    """S9 belly-tank gauge: brass, 0-100 LBS of water, needle at 80, big painted '80 LBS' window"""
    im = Image.new("RGB", (size, size), (40, 30, 24)); d = ImageDraw.Draw(im); c = size / 2; R = size * 0.47
    d.ellipse([c - R, c - R, c + R, c + R], fill=(196, 150, 70)); d.ellipse([c - R * 0.9, c - R * 0.9, c + R * 0.9, c + R * 0.9], fill=(110, 80, 36))
    Rf = R * 0.86
    face = grain(size, size, 7, (236, 228, 206), 8, streak=False); fm = Image.new("L", (size, size), 0)
    ImageDraw.Draw(fm).ellipse([c - Rf, c - Rf, c + Rf, c + Rf], fill=255); im.paste(face, (0, 0), fm)
    a0, a1 = math.radians(210), math.radians(-30)
    def P(v, r):
        a = a0 + (a1 - a0) * v / 100; return (c + r * math.cos(a), c - r * math.sin(a))
    # blue water band to 80
    for v in range(0, 81):
        d.line([P(v, Rf * 0.78), P(v, Rf * 0.9)], fill=(70, 140, 200), width=9)
    for v in range(0, 101, 5):
        big = v % 10 == 0
        d.line([P(v, Rf * (0.72 if big else 0.8)), P(v, Rf * 0.94)], fill=(26, 20, 18), width=9 if big else 4)
    fn = font("ROCKB.TTF", int(size * 0.06))
    for v in (0, 20, 40, 60, 100):
        x, y = P(v, Rf * 0.6); d.text((x, y), str(v), font=fn, fill=(26, 20, 18), anchor="mm")
    d.rounded_rectangle([c - Rf * 0.36, c + Rf * 0.38, c + Rf * 0.36, c + Rf * 0.66], radius=20, fill=(26, 22, 30))
    d.text((c, c + Rf * 0.52), "80 LBS", font=font("ROCKEB.TTF", int(size * 0.085)), fill=(250, 214, 90), anchor="mm")
    d.text((c, c - Rf * 0.22), "WATER", font=font("GARABD.TTF", int(size * 0.06)), fill=(60, 90, 130), anchor="mm")
    # needle at 80 (painted into the gauge texture; the 3D needle cap sits on top)
    x, y = P(80, Rf * 0.86); d.line([(c, c), (x, y)], fill=(190, 28, 24), width=16); d.ellipse([c - 30, c - 30, c + 30, c + 30], fill=(60, 40, 20))
    gl = Image.new("L", (size, size), 0); ImageDraw.Draw(gl).ellipse([c - Rf * 0.8, c - Rf * 0.95, c + Rf * 0.25, c - Rf * 0.15], fill=55)
    gl = gl.filter(ImageFilter.GaussianBlur(size * 0.04)); im = Image.composite(Image.new("RGB", im.size, (255, 255, 255)), im, gl)
    am = Image.new("L", (size, size), 0); ImageDraw.Draw(am).ellipse([c - R, c - R, c + R, c + R], fill=255)   # round: no square corners
    im = im.convert("RGBA"); im.putalpha(am)
    im.save(os.path.join(OUT, out)); print("wrote", out)


def certificate(out, w=1100, h=760, seed=1, swollen=False):
    """1860s share certificate: cream paper, green guilloche border, engraved vignette, 'ONE HUNDRED SHARES'"""
    r = random.Random(seed)
    im = grain(w, h, seed, (236, 226, 196), 8, streak=False); d = ImageDraw.Draw(im)
    g = (46, 98, 70) if seed % 2 else (120, 60, 40)
    for k in range(6):   # guilloche bands
        m = 18 + k * 7
        d.rounded_rectangle([m, m, w - m, h - m], radius=30, outline=g, width=2 if k % 2 else 4)
    for t in range(0, 720):
        a = t / 720 * 2 * math.pi
        for (cx, cy) in ((90, 90), (w - 90, 90), (90, h - 90), (w - 90, h - 90)):
            rr = 50 + 12 * math.sin(a * 9)
            d.point((cx + rr * math.cos(a), cy + rr * math.sin(a)), fill=g)
    d.text((w / 2, 140), "INCORPORATED UNDER THE LAWS OF THE STATE OF NEW YORK", font=font("GARA.TTF", 22), fill=(60, 50, 40), anchor="mm")
    d.text((w / 2, 215), "CERTIFICATE OF STOCK", font=font("PLAYBILL.TTF", 96), fill=g, anchor="mm")
    d.ellipse([w / 2 - 110, 280, w / 2 + 110, 470], outline=g, width=4)   # engraved vignette: a steam train
    d.rectangle([w / 2 - 70, 380, w / 2 + 40, 420], fill=(60, 50, 40)); d.rectangle([w / 2 + 10, 350, w / 2 + 40, 380], fill=(60, 50, 40))
    d.rectangle([w / 2 - 60, 345, w / 2 - 45, 380], fill=(60, 50, 40))
    for x in (w / 2 - 50, w / 2 - 10, w / 2 + 25): d.ellipse([x - 16, 410, x + 16, 442], outline=(60, 50, 40), width=4)
    for k in range(4): d.ellipse([w / 2 - 70 - k * 20, 300 - k * 14, w / 2 - 40 - k * 16, 330 - k * 12], outline=(120, 110, 100), width=3)
    d.text((w / 2, 520), "ONE HUNDRED SHARES", font=font("ROCKB.TTF", 54), fill=(40, 30, 24), anchor="mm")
    for k in range(3):
        d.line([(160, 585 + k * 30), (w - 160, 585 + k * 30)], fill=(120, 110, 96), width=2)
    d.text((240, 680), "No. %04d" % r.randint(100, 9999), font=font("georgiai.ttf", 26), fill=(150, 30, 30), anchor="mm")
    d.ellipse([w - 300, 610, w - 190, 720], fill=(170, 30, 34))   # red seal
    d.text((w - 245, 665), "SEAL", font=font("GARABD.TTF", 22), fill=(250, 220, 200), anchor="mm")
    im = im.filter(ImageFilter.GaussianBlur(0.5))
    im.save(os.path.join(OUT, out)); print("wrote", out)


def quote_board(out, w=2400, h=1200):
    """the exchange's chalk board of railroad prices: dark slate in a wooden frame, chalk numbers in rows"""
    rng = np.random.default_rng(3)
    a = rng.normal(0, 1, (h // 6, w // 6)); sl = Image.fromarray((np.clip(30 + a * 6, 0, 255)).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    im = Image.merge("RGB", (sl, Image.eval(sl, lambda v: v + 6), Image.eval(sl, lambda v: v + 4)))
    d = ImageDraw.Draw(im); ch = (232, 230, 220)
    d.text((w / 2, 90), "RAILROAD SHARES", font=font("PLAYBILL.TTF", 150), fill=ch, anchor="mm")
    rows = [("ERIE", "62 1/2", "+3"), ("N.Y. CENTRAL", "118", "+1/2"), ("HUDSON RIVER", "121 3/4", "-1"), ("READING", "98 1/8", "+2"),
            ("MICH. SOUTHERN", "74", "+5/8"), ("PACIFIC MAIL", "189", "-2"), ("ROCK ISLAND", "103 1/2", "+1"), ("CANTON CO.", "41 3/8", "+4")]
    f1 = font("ROCKB.TTF", 64); f2 = font("ROCKEB.TTF", 72)
    for k, (n, p, ch_) in enumerate(rows):
        y = 230 + k * 118
        d.text((160, y), n, font=f1, fill=ch, anchor="lm"); d.text((w * 0.66, y), p, font=f2, fill=(250, 236, 170), anchor="mm")
        d.text((w * 0.86, y), ch_, font=f1, fill=(170, 230, 170) if ch_.startswith("+") else (240, 160, 150), anchor="mm")
        d.line([(140, y + 52), (w - 140, y + 52)], fill=(90, 92, 90), width=2)
    # chalk dust smears
    sm = Image.new("L", (w, h), 0); sd = ImageDraw.Draw(sm)
    for _ in range(40):
        x, y = rng.uniform(0, w), rng.uniform(0, h); sd.ellipse([x, y, x + rng.uniform(80, 400), y + rng.uniform(20, 80)], fill=int(rng.uniform(10, 30)))
    sm = sm.filter(ImageFilter.GaussianBlur(30)); im = Image.composite(Image.new("RGB", im.size, (200, 200, 196)), im, sm)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    im.save(os.path.join(OUT, out)); print("wrote", out)


if __name__ == "__main__":
    random.seed(1)
    painted_board(2400, 700, 2, (150, 104, 62), (236, 220, 180), [("CATTLE BOUGHT", "PLAYBILL.TTF", 300, (150, 30, 26), 0.36, 6), ("BY WEIGHT", "ROCKEB.TTF", 190, (30, 24, 20), 0.74, 18)],
                  border=(150, 30, 26), out="sign_weight.png")
    painted_board(1600, 360, 3, (120, 84, 52), (30, 26, 24), [("PRICE PER POUND", "ROCKEB.TTF", 112, (236, 210, 120), 0.5, 10)], border=(200, 170, 90), out="plate_ppp.png")
    for k, (t, pc, ink) in enumerate([("GENERAL STORE", (232, 216, 176), (40, 30, 24)), ("FEED & SEED", (52, 82, 64), (240, 226, 180)), ("SALOON", (130, 34, 30), (246, 230, 190)),
                                      ("LIVERY", (40, 52, 80), (240, 220, 160)), ("BANK", (236, 226, 200), (90, 30, 30)), ("HOTEL", (60, 40, 30), (246, 220, 140))]):
        painted_board(1800, 420, 10 + k, (140, 100, 62), pc, [(t, "PLAYBILL.TTF", 330, ink, 0.53, 10)], border=ink, out="shop_%d.png" % k)
    dial("dial.png"); gauge("gauge.png")
    for k in range(4): certificate("cert_%d.png" % k, seed=k + 1)
    quote_board("quotes.png")
