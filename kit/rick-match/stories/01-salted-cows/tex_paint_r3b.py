"""01 salted cows r3b: trading-floor v2 textures (user: "screens with moving graphs and headlines... a big stock display in
the middle like an actual Wall Street trading floor"). PIL only.
python tex_paint_r3b.py -> tex/ticker_band.png, headline_crawl.png, news_*.png, post_sign.png, chart_*.png"""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tex_paint_r3 import font, TICK, OUT

FR = ["1/8", "1/4", "3/8", "1/2", "5/8", "3/4", "7/8"]


def led(a, pitch=7, on=5, glow_r=5, glow=0.6):
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; dots = ((xx % pitch < on) & (yy % pitch < on)).astype(float)
    a = a * (0.3 + 0.7 * dots[..., None])
    g = np.asarray(Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(glow_r)), float)
    return (a + g * glow).clip(0, 255).astype(np.uint8)


def ticker_band(out, w=6400, h=220):
    """a wrap-around LED ticker for the central post: symbol, price, a red 'down' triangle and the drop - everything red"""
    im = Image.new("RGB", (w, h), (8, 6, 6)); d = ImageDraw.Draw(im); r = random.Random(11); f = font("consolab.ttf", 120)
    x = 30
    items = ["COW&CO"] + r.sample(TICK[1:], len(TICK) - 1) + ["COW&CO"] + r.sample(TICK[1:], 6)
    for t in items:
        hot = t == "COW&CO"
        txt = "%s %d %s" % (t, r.randint(1, 3) if hot else r.randint(4, 120), r.choice(FR))
        d.text((x, h / 2), txt, font=f, fill=(255, 190, 50) if not hot else (255, 255, 255), anchor="lm"); x += d.textlength(txt, font=f) + 40
        tri = [(x, h / 2 - 40), (x + 70, h / 2 - 40), (x + 35, h / 2 + 30)]; d.polygon(tri, fill=(255, 50, 36)); x += 90
        dn = "%d%%" % (r.randint(84, 97) if hot else r.randint(3, 40))
        d.text((x, h / 2), dn, font=f, fill=(255, 50, 36), anchor="lm"); x += d.textlength(dn, font=f) + 160
        if x > w - 900: break
    Image.fromarray(led(np.asarray(im, float), 9, 7, 6)).save(os.path.join(OUT, out))


def headline_crawl(out, w=8000, h=200):
    im = Image.new("RGB", (w, h), (10, 6, 4)); d = ImageDraw.Draw(im); f = font("consolab.ttf", 118)
    txt = ("   *** NEWS ***   COW & CO. SHARES COLLAPSE 97%   ***   'WATERED STOCK': HERD WAS PUFFED UP WITH WATER   ***"
           "   PANIC SELLING ON THE FLOOR   ***   TRADING HALTED IN COW & CO.   ***   DOW SLIDES   ***")
    d.text((10, h / 2), txt, font=f, fill=(255, 150, 30), anchor="lm")
    Image.fromarray(led(np.asarray(im, float), 8, 6, 5)).save(os.path.join(OUT, out))


def news(out, head, sub, seed, phos=(255, 176, 40), w=800, h=600):
    """a CRT with a big flashing headline over a crashing chart"""
    r = random.Random(seed); bg = (14, 8, 6)
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im); fb = font("consolab.ttf", 74); fs = font("consola.ttf", 30)
    d.rectangle([0, 0, w, 64], fill=(200, 30, 24)); d.text((w / 2, 32), "NEWS FLASH", font=font("consolab.ttf", 44), fill=(255, 240, 220), anchor="mm")
    y = 110
    for line in head.split("|"): d.text((w / 2, y), line, font=fb, fill=phos, anchor="mm"); y += 84
    pts = []; yy = h - 250
    for i in range(30):
        x = 40 + i * (w - 80) / 29; yy += r.uniform(-8, 6) if i < 14 else r.uniform(6, 16); pts.append((x, min(h - 70, yy)))
    d.line(pts, fill=(255, 60, 40), width=6)
    d.text((40, h - 40), sub, font=fs, fill=phos, anchor="lm")
    a = np.asarray(im, float); a[::3] *= 0.55
    g = np.asarray(Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), float); a = (a * 0.85 + g * 0.55).clip(0, 255)
    Y, X = np.mgrid[0:h, 0:w]; vig = 1 - 0.5 * (((X - w / 2) / (w / 2)) ** 2 + ((Y - h / 2) / (h / 2)) ** 2) ** 1.5
    Image.fromarray((a * vig.clip(0.2, 1)[..., None]).clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, out))


def chart(out, seed, w=1200, h=600):
    """a wide green-phosphor chart strip (scrolls sideways on the screens): a ragged line that falls off a cliff"""
    r = random.Random(seed); im = Image.new("RGB", (w, h), (4, 14, 8)); d = ImageDraw.Draw(im); f = font("consolab.ttf", 40)
    for gx in range(0, w, 100): d.line([(gx, 0), (gx, h)], fill=(14, 50, 26))
    for gy in range(0, h, 100): d.line([(0, gy), (w, gy)], fill=(14, 50, 26))
    y = 140; pts = []
    for i in range(61):
        x = i * w / 60; y += r.uniform(-12, 12) if (i % 30) < 18 else r.uniform(8, 30); y = min(h - 60, max(80, y))
        if i == 30: y = 140 + r.uniform(-20, 20)   # tiles: the line repeats every half width
        pts.append((x, y))
    d.line(pts, fill=(90, 255, 130), width=6)
    d.text((24, 20), "COW&CO  %s" % r.choice(["1 MIN", "5 MIN", "DAILY"]), font=f, fill=(90, 255, 130))
    a = np.asarray(im, float); a[::3] *= 0.6
    g = np.asarray(Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float)
    Image.fromarray((a * 0.85 + g * 0.6).clip(0, 255).astype(np.uint8)).save(os.path.join(OUT, out))


def post_sign(out, w=1600, h=400):
    im = Image.new("RGB", (w, h), (24, 40, 70)); d = ImageDraw.Draw(im)
    d.rectangle([10, 10, w - 10, h - 10], outline=(220, 190, 110), width=12)
    d.text((w / 2, h / 2 - 50), "POST 7", font=font("ROCKEB.TTF", 150), fill=(240, 220, 160), anchor="mm")
    d.text((w / 2, h / 2 + 100), "COW & CO.  -  CATTLE  -  DAIRY", font=font("consolab.ttf", 70), fill=(240, 230, 200), anchor="mm")
    im.save(os.path.join(OUT, out))


if __name__ == "__main__":
    ticker_band("ticker_band.png"); headline_crawl("headline_crawl.png"); post_sign("post_sign.png")
    heads = [("COW & CO.|-97%", "SHARES IN FREEFALL"), ("WATERED|STOCK!", "HERD PUFFED UP WITH WATER"), ("PANIC|SELLING", "FLOOR IN CHAOS"),
             ("TRADING|HALTED", "COW & CO. SUSPENDED"), ("SELL!|SELL!|SELL!", "ALL ORDERS AT MARKET"), ("DOW|PLUNGES", "WORST DAY SINCE 1929")]
    for k, (hd, sb) in enumerate(heads): news("news_%d.png" % k, hd, sb, k, phos=[(255, 176, 40), (90, 255, 130)][k % 2])
    for k in range(4): chart("chart_%d.png" % k, k)
    print("ok")
