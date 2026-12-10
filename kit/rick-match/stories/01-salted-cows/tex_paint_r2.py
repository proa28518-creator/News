"""01 salted cows r2: painted textures for the money pile and the modern trading floor, PIL only.
python -I tex_paint_r2.py -> tex/bill.png, sack_dollar.png, screen_*.png, ticker.png, wall_chart.png, tower_windows.png"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex"); os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/"
def font(n, s): return ImageFont.truetype(F + n, s)


def bill(out, w=1000, h=430):
    """a cartoon greenback: pale green paper, dark green border with corner numbers, a big oval with a $ in it"""
    im = Image.new("RGB", (w, h), (196, 214, 176)); d = ImageDraw.Draw(im)
    r = np.random.default_rng(3); n = (r.random((h, w)) * 18).astype(np.uint8)
    im = Image.fromarray(np.clip(np.asarray(im, int) - n[..., None] // 2, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    g = (46, 92, 58)
    d.rectangle([14, 14, w - 15, h - 15], outline=g, width=14); d.rectangle([40, 40, w - 41, h - 41], outline=g, width=4)
    d.ellipse([w / 2 - 150, h / 2 - 140, w / 2 + 150, h / 2 + 140], fill=(150, 182, 132), outline=g, width=10)
    f = font("ROCKEB.TTF", 230); d.text((w / 2, h / 2 + 6), "$", font=f, fill=g, anchor="mm")
    f2 = font("ROCKEB.TTF", 90)
    for (x, y) in ((95, 100), (w - 95, 100), (95, h - 100), (w - 95, h - 100)): d.text((x, y), "100", font=f2, fill=g, anchor="mm")
    for k in range(9):   # guilloche wiggles either side of the oval
        pts = [(x, h / 2 + 70 * math.sin(x / 26 + k) * (0.4 + 0.07 * k)) for x in range(180, w // 2 - 160, 4)]
        d.line(pts, fill=(80, 120, 84), width=2); d.line([(w - x, y) for x, y in pts], fill=(80, 120, 84), width=2)
    im.save(os.path.join(OUT, out))


def sack_dollar(out, s=800):
    """a stencilled $ for the money sacks (RGBA, ink on transparent)"""
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([s * 0.12, s * 0.12, s * 0.88, s * 0.88], outline=(40, 30, 20, 235), width=int(s * 0.04))
    d.text((s / 2, s / 2 + s * 0.03), "$", font=font("ROCKEB.TTF", int(s * 0.62)), fill=(40, 30, 20, 240), anchor="mm")
    im = im.filter(ImageFilter.GaussianBlur(1.2)); im.save(os.path.join(OUT, out))


def screen(out, kind, seed, w=960, h=600):
    """a trading monitor: dark UI, grid, a price line or candlesticks, ticker labels, a red/green change"""
    r = random.Random(seed); im = Image.new("RGB", (w, h), (10, 14, 22)); d = ImageDraw.Draw(im)
    for x in range(0, w, 60): d.line([(x, 60), (x, h - 30)], fill=(26, 34, 48))
    for y in range(60, h - 30, 50): d.line([(0, y), (w, y)], fill=(26, 34, 48))
    d.rectangle([0, 0, w, 50], fill=(20, 28, 42))
    sym = "".join(r.choice("ABCDEFGHKLMNPRSTWXZ") for _ in range(4)); up = kind != "down"
    d.text((16, 25), sym, font=font("arialbd.ttf", 30), fill=(230, 236, 244), anchor="lm")
    ch = r.uniform(2, 38) * (1 if up else -1)
    d.text((w - 16, 25), ("+" if up else "") + "%.2f%%" % ch, font=font("arialbd.ttf", 30), fill=(60, 220, 120) if up else (240, 70, 70), anchor="rm")
    n = 48; v = 0.5; pts = []
    for k in range(n):
        v += r.gauss(0.012 if up else -0.012, 0.03); v = min(0.95, max(0.05, v))
        if kind == "moon" and k > n * 0.7: v = min(0.97, v + 0.06)
        pts.append((20 + k * (w - 40) / (n - 1), h - 40 - v * (h - 120)))
    if kind == "candles":
        for k, (x, y) in enumerate(pts[:-1]):
            y2 = pts[k + 1][1]; c = (60, 220, 120) if y2 < y else (240, 70, 70)
            d.line([(x + 8, min(y, y2) - 12), (x + 8, max(y, y2) + 12)], fill=c, width=2); d.rectangle([x + 3, min(y, y2), x + 13, max(y, y2) + 2], fill=c)
    else:
        c = (60, 220, 120) if up else (240, 70, 70)
        d.polygon(pts + [(pts[-1][0], h - 30), (pts[0][0], h - 30)], fill=(c[0] // 6, c[1] // 6, c[2] // 6)); d.line(pts, fill=c, width=5)
    for k in range(5): d.text((w - 12, 80 + k * 90), "%.1f" % (r.uniform(10, 990)), font=font("arial.ttf", 20), fill=(120, 140, 170), anchor="rm")
    im.save(os.path.join(OUT, out))


def ticker(out, w=4096, h=160, seed=4):
    """the LED stock ticker band: symbols, prices, green up / red down arrows"""
    r = random.Random(seed); im = Image.new("RGB", (w, h), (6, 8, 10)); d = ImageDraw.Draw(im); x = 20
    f = font("arialbd.ttf", 92)
    while x < w - 200:
        sym = "".join(r.choice("ABCDEFGHKLMNPRSTWXZ") for _ in range(r.choice((3, 4)))); up = r.random() < 0.62
        t = "%s %.2f %s%.2f" % (sym, r.uniform(8, 640), "\u25b2" if up else "\u25bc", r.uniform(0.1, 9.9))
        d.text((x, h / 2), t, font=f, fill=(80, 255, 140) if up else (255, 80, 80), anchor="lm"); x += d.textlength(t, font=f) + 90
    im.save(os.path.join(OUT, out))


def wall_chart(out, w=2400, h=1200):
    """the big wall screen: one stock rocketing up, a fat headline"""
    im = Image.new("RGB", (w, h), (8, 12, 22)); d = ImageDraw.Draw(im)
    for x in range(0, w, 100): d.line([(x, 180), (x, h - 60)], fill=(24, 32, 50), width=2)
    for y in range(180, h - 60, 100): d.line([(0, y), (w, y)], fill=(24, 32, 50), width=2)
    d.rectangle([0, 0, w, 150], fill=(18, 26, 44))
    d.text((40, 75), "COW & CO.  (MOO)", font=font("arialbd.ttf", 96), fill=(240, 244, 250), anchor="lm")
    d.text((w - 40, 75), "+412.00%", font=font("arialbd.ttf", 104), fill=(70, 235, 130), anchor="rm")
    r = random.Random(2); v = 0.08; pts = []
    for k in range(90):
        v += r.gauss(0.004, 0.012) + (0.03 if k > 60 else 0); v = min(0.95, max(0.03, v))
        pts.append((60 + k * (w - 120) / 89, h - 80 - v * (h - 300)))
    d.polygon(pts + [(pts[-1][0], h - 60), (pts[0][0], h - 60)], fill=(14, 60, 36)); d.line(pts, fill=(70, 235, 130), width=12)
    im.save(os.path.join(OUT, out))


def tower_windows(out, w=1024, h=1024, seed=6, night=False):
    """skyscraper curtain wall: a grid of glass panes, some lit, mullions, a sky reflection gradient"""
    r = random.Random(seed); im = Image.new("RGB", (w, h), (40, 52, 66)); d = ImageDraw.Draw(im)
    cols, rows = 16, 24; pw, ph = w / cols, h / rows
    for j in range(rows):
        for i in range(cols):
            t = j / rows; base = (int(120 + 60 * (1 - t)), int(150 + 50 * (1 - t)), int(178 + 40 * (1 - t)))
            if r.random() < 0.18: base = (232, 214, 160)
            base = tuple(max(0, min(255, c + r.randint(-14, 14))) for c in base)
            d.rectangle([i * pw + 3, j * ph + 3, (i + 1) * pw - 3, (j + 1) * ph - 4], fill=base)
    im.save(os.path.join(OUT, out))


if __name__ == "__main__":
    bill("bill.png"); sack_dollar("sack_dollar.png")
    for k, kind in enumerate(["up", "candles", "moon", "down", "up", "candles", "up", "moon"]): screen("screen_%d.png" % k, kind, k + 1)
    ticker("ticker.png"); wall_chart("wall_chart.png"); tower_windows("tower_windows.png"); tower_windows("tower_windows_b.png", seed=9)
    print("painted")
