"""01 salted cows r3: painted textures for the 1980s trading floor (user r3: "a normal 1980s trading floor, people
screaming, papers everywhere, stocks plummeting... communicate what watered stock means"). PIL only.
python -I tex_paint_r3.py -> tex/crt_*.png, quote_board.png, watered_board.png, newspaper.png, placard.png, slip_*.png, clock.png"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex"); os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/"
def font(n, s):
    for nm in (n, "consola.ttf", "arial.ttf"):
        try: return ImageFont.truetype(F + nm, s)
        except OSError: pass
TICK = ["COW&CO", "BEEF", "MILK", "HIDE", "RANCH", "PRAIRIE", "STEER", "DAIRY", "OATS", "CORN", "RAIL", "STEEL", "SALT", "HAY"]


def crt(out, seed, phos=(80, 255, 120), w=800, h=600):
    """a 1980s terminal: phosphor text on near-black, scanlines, a crashing line chart, SELL flashing, a soft bloom"""
    r = random.Random(seed); bg = tuple(int(c * 0.06) for c in phos)
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im); f = font("consolab.ttf", 34); fs = font("consola.ttf", 26)
    d.text((24, 18), "QUOTRON  %02d:%02d  ** MARKET ALERT **" % (r.randint(9, 15), r.randint(0, 59)), font=fs, fill=phos)
    d.line([(20, 58), (w - 20, 58)], fill=phos, width=2)
    if seed % 3 != 2:   # a chart diving off a cliff
        pts = []; y = 120 + r.uniform(0, 40)
        for i in range(40):
            x = 40 + i * (w - 80) / 39
            y += r.uniform(-14, 10) if i < 22 else r.uniform(4, 26)
            pts.append((x, min(h - 150, y)))
        for gx in range(40, w - 40, 90): d.line([(gx, 80), (gx, h - 140)], fill=tuple(c // 5 for c in phos))
        d.line(pts, fill=phos, width=5)
        d.text((w - 30, h - 138), "COW&CO  -%d%%" % r.randint(38, 92), font=f, fill=(255, 70, 50), anchor="rs")
    else:   # a column of quotes, all down
        for i, t in enumerate(r.sample(TICK, 9)):
            yy = 80 + i * 44; px = r.randint(2, 98)
            d.text((40, yy), "%-8s %3d %s" % (t, px, ["1/8", "1/4", "3/8", "1/2", "5/8", "3/4"][r.randint(0, 5)]), font=f, fill=phos)
            d.text((w - 40, yy), "-%d" % r.randint(3, 40), font=f, fill=(255, 70, 50), anchor="ra")
    if seed % 2 == 0: d.rectangle([w / 2 - 170, h - 110, w / 2 + 170, h - 40], fill=(255, 60, 40)); d.text((w / 2, h - 75), "SELL! SELL!", font=f, fill=(0, 0, 0), anchor="mm")
    else: d.text((40, h - 90), "> ORDER ____ SHRS @ MKT_", font=f, fill=phos)
    a = np.asarray(im, float)
    a[::3] *= 0.55   # scanlines
    glow = np.asarray(Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), float)
    a = (a * 0.85 + glow * 0.55).clip(0, 255)
    yy, xx = np.mgrid[0:h, 0:w]; vig = 1 - 0.5 * (((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) ** 1.5   # curved-tube falloff
    Image.fromarray((a * vig.clip(0.2, 1)[..., None]).clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, out))


def quote_board(out, w=3200, h=760):
    """the big board: black panel, dot-matrix amber rows, everything red and falling, COW & CO. at the top in flashing red"""
    im = Image.new("RGB", (w, h), (12, 10, 10)); d = ImageDraw.Draw(im); r = random.Random(4)
    f = font("consolab.ttf", 86); fb = font("ROCKEB.TTF", 120)
    d.rectangle([0, 0, w, 150], fill=(40, 6, 6)); d.text((w / 2, 76), "COW & CO.   2 1/8   \u25bc 97 7/8     TRADING HALTED?", font=fb, fill=(255, 52, 40), anchor="mm")
    cols = 3; cw = w / cols
    for c in range(cols):
        for i in range(6):
            t = r.choice(TICK[1:]); y = 190 + i * 92; x = c * cw + 40
            d.text((x, y), "%-7s %3d" % (t, r.randint(4, 120)), font=f, fill=(255, 176, 40))
            d.text((x + cw - 90, y), "\u25bc%d" % r.randint(2, 48), font=f, fill=(255, 52, 40), anchor="ra")
    a = np.asarray(im, float)
    yy, xx = np.mgrid[0:h, 0:w]; dots = ((xx % 7 < 5) & (yy % 7 < 5)).astype(float)   # LED dot grid
    a = a * (0.35 + 0.65 * dots[..., None])
    glow = np.asarray(Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float)
    Image.fromarray((a + glow * 0.6).clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, out))


def watered_board(out, w=2400, h=1000):
    """the explainer: what WATERED STOCK means, as a cow full of water -> a share full of water"""
    im = Image.new("RGB", (w, h), (24, 40, 34)); d = ImageDraw.Draw(im)
    d.rectangle([18, 18, w - 19, h - 19], outline=(196, 160, 80), width=16)
    d.text((w / 2, 150), "WATERED STOCK", font=font("ROCKEB.TTF", 190), fill=(255, 220, 120), anchor="mm")
    f = font("ROCKB.TTF", 76); fs = font("ROCK.TTF", 62)
    # cow full of water = share full of water, drawn simply
    cx, cy = 520, 560
    d.ellipse([cx - 260, cy - 150, cx + 260, cy + 150], fill=(236, 232, 220), outline=(20, 20, 20), width=10)
    for (px, py, rr) in ((-120, -40, 60), (90, 50, 75), (170, -70, 40)): d.ellipse([cx + px - rr, cy + py - rr * 0.7, cx + px + rr, cy + py + rr * 0.7], fill=(40, 34, 30))
    d.ellipse([cx + 200, cy - 150, cx + 380, cy - 10], fill=(236, 232, 220), outline=(20, 20, 20), width=10)
    for lx in (-180, -80, 90, 190): d.line([(cx + lx, cy + 130), (cx + lx, cy + 250)], fill=(20, 20, 20), width=22)
    for k in range(6): d.text((cx - 150 + k * 60, cy - 10 + (k % 2) * 30), "~", font=f, fill=(80, 150, 255))
    d.text((cx, cy + 290), "COW FULL OF WATER", font=fs, fill=(240, 236, 220), anchor="mm")
    d.text((w / 2, cy), "=", font=font("ROCKEB.TTF", 220), fill=(255, 220, 120), anchor="mm")
    sx = w - 560
    d.rectangle([sx - 220, cy - 220, sx + 220, cy + 180], fill=(244, 232, 200), outline=(20, 20, 20), width=10)
    d.text((sx, cy - 150), "SHARE", font=f, fill=(40, 30, 20), anchor="mm"); d.text((sx, cy - 50), "$100", font=font("ROCKEB.TTF", 110), fill=(40, 30, 20), anchor="mm")
    d.text((sx, cy + 60), "really worth $5", font=font("ROCK.TTF", 48), fill=(200, 40, 30), anchor="mm")
    for k in range(5): d.text((sx - 150 + k * 70, cy + 120), "~", font=f, fill=(80, 150, 255))
    d.text((sx, cy + 290), "SHARE FULL OF WATER", font=fs, fill=(240, 236, 220), anchor="mm")
    d.text((w / 2, h - 62), "Puffed up to look worth more than it is.", font=fs, fill=(255, 220, 120), anchor="mm")
    im.filter(ImageFilter.GaussianBlur(0.6)).save(os.path.join(OUT, out))


def newspaper(out, w=1100, h=1400):
    im = Image.new("RGB", (w, h), (236, 230, 214)); d = ImageDraw.Draw(im); r = random.Random(9)
    d.text((w / 2, 80), "THE DAILY TICKER", font=font("ROCKEB.TTF", 96), fill=(20, 20, 20), anchor="mm")
    d.line([(40, 150), (w - 40, 150)], fill=(20, 20, 20), width=6)
    d.text((w / 2, 300), "COW & CO.", font=font("ROCKEB.TTF", 170), fill=(20, 20, 20), anchor="mm")
    d.text((w / 2, 470), "CRASH!", font=font("ROCKEB.TTF", 190), fill=(170, 20, 20), anchor="mm")
    d.text((w / 2, 600), "\"WATERED STOCK\" SCANDAL ROCKS FLOOR", font=font("ROCKB.TTF", 50), fill=(20, 20, 20), anchor="mm")
    d.rectangle([60, 660, w / 2 - 20, 1020], fill=(150, 146, 136))   # photo block
    for col in range(2):
        for i in range(26):
            x0 = 60 + col * (w / 2 - 40) if col else w / 2 + 10; y = 670 + i * 26 if col else 1040 + i * 13
            if y > h - 40: break
            d.line([(x0, y), (x0 + r.uniform(300, w / 2 - 80), y)], fill=(90, 88, 84), width=6)
    a = np.asarray(im, float) * (0.92 + 0.08 * np.random.default_rng(2).random((h, w, 1)))
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, out))


def placard(out, w=1000, h=600):
    im = Image.new("RGB", (w, h), (250, 244, 226)); d = ImageDraw.Draw(im)
    d.rectangle([12, 12, w - 13, h - 13], outline=(170, 30, 30), width=14)
    d.text((w / 2, 140), "COW & CO.", font=font("ROCKEB.TTF", 130), fill=(30, 30, 30), anchor="mm")
    d.text((w / 2, 320), "$100 A SHARE!", font=font("ROCKEB.TTF", 120), fill=(170, 30, 30), anchor="mm")
    d.text((w / 2, 490), "(mostly water)", font=font("ROCK.TTF", 54), fill=(90, 90, 90), anchor="mm")
    im.save(os.path.join(OUT, out))


def slip(out, col, seed, w=420, h=300):
    """a trading slip: coloured card, printed boxes, a pencil scrawl"""
    r = random.Random(seed); im = Image.new("RGB", (w, h), col); d = ImageDraw.Draw(im)
    dk = tuple(int(c * 0.55) for c in col)
    d.rectangle([10, 10, w - 11, h - 11], outline=dk, width=4)
    for y in (70, 140, 210): d.line([(20, y), (w - 20, y)], fill=dk, width=3)
    d.text((24, 22), r.choice(["SELL", "BUY", "SELL", "SELL"]), font=font("ROCKEB.TTF", 40), fill=(170, 30, 30))
    for y in (100, 170, 240):
        pts = [(30 + i * 12, y + 10 * math.sin(i * 1.3 + seed) + r.uniform(-5, 5)) for i in range(r.randint(10, 28))]
        d.line(pts, fill=(50, 50, 70), width=5)
    im.save(os.path.join(OUT, out))


def clock(out, s=800):
    im = Image.new("RGB", (s, s), (40, 34, 30)); d = ImageDraw.Draw(im)
    d.ellipse([20, 20, s - 20, s - 20], fill=(244, 238, 224), outline=(30, 26, 22), width=30)
    for k in range(12):
        a = k * math.pi / 6; d.line([(s / 2 + 300 * math.sin(a), s / 2 - 300 * math.cos(a)), (s / 2 + 340 * math.sin(a), s / 2 - 340 * math.cos(a))], fill=(30, 26, 22), width=16)
    for a, L_, wd in ((math.radians(95), 200, 22), (math.radians(300), 290, 14)): d.line([(s / 2, s / 2), (s / 2 + L_ * math.sin(a), s / 2 - L_ * math.cos(a))], fill=(30, 26, 22), width=wd)
    im.save(os.path.join(OUT, out))


if __name__ == "__main__":
    for k in range(8): crt("crt_%d.png" % k, k, phos=[(80, 255, 120), (255, 176, 40)][k % 2])
    quote_board("quote_board.png"); watered_board("watered_board.png"); newspaper("newspaper.png"); placard("placard.png"); clock("clock.png")
    for k, c in enumerate([(246, 244, 236), (250, 232, 120), (250, 180, 196), (180, 220, 250), (246, 244, 236)]): slip("slip_%d.png" % k, c, k)
    print("ok")
