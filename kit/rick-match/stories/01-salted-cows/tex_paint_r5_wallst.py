"""r5 wallst: paint the textures for the Wall Street section (new files only, tex/r5_wallst/).
python -I tex_paint_r5_wallst.py"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex", "r5_wallst"); os.makedirs(OUT, exist_ok=True)
F = "C:/Windows/Fonts/"
def font(n, s):
    for nm in (n, "consolab.ttf", "arial.ttf"):
        try: return ImageFont.truetype(F + nm, s)
        except Exception: pass
    return ImageFont.load_default()

def led_dots(im, pitch=6, dark=0.55):
    """LED-board look: a dot grid multiplied over the image"""
    w, h = im.size; m = Image.new("L", (w, h), int(255 * dark)); d = ImageDraw.Draw(m)
    for y in range(0, h, pitch):
        for x in range(0, w, pitch): d.ellipse([x + 1, y + 1, x + pitch - 1, y + pitch - 1], fill=255)
    out = Image.composite(im, Image.new("RGB", (w, h), (0, 0, 0)), m)
    return Image.blend(im, out, 0.55)

W, H = 1200, 1000
# ---- board base: header, chart grid, axis labels (the crash line is its own layer)
im = Image.new("RGB", (W, H), (10, 9, 12)); d = ImageDraw.Draw(im)
d.rectangle([0, 0, W, 170], fill=(34, 10, 10))
d.text((W / 2, 92), "COW & CO.", font=font("ROCKEB.TTF", 150), fill=(255, 200, 60), anchor="mm")
d.text((W / 2, 205), "SHARES  -  NYSE", font=font("consolab.ttf", 46), fill=(230, 220, 200), anchor="mm")
cx0, cx1, cy0, cy1 = 110, 1150, 260, 760
for k in range(6):
    y = cy0 + (cy1 - cy0) * k / 5; d.line([cx0, y, cx1, y], fill=(40, 60, 46), width=3)
    d.text((cx0 - 12, y), "%d" % (100 - 20 * k), font=font("consolab.ttf", 34), fill=(150, 200, 160), anchor="rm")
for k in range(9):
    x = cx0 + (cx1 - cx0) * k / 8; d.line([x, cy0, x, cy1], fill=(32, 50, 38), width=2)
d.line([cx0, cy1, cx1, cy1], fill=(170, 210, 180), width=5); d.line([cx0, cy0, cx0, cy1], fill=(170, 210, 180), width=5)
im = led_dots(im); im.save(os.path.join(OUT, "board_base.png"))

# ---- the crash line (RGBA): climbs (green) to a peak at u=0.62, then plunges (red) off the bottom
ln = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ln)
r = random.Random(4); pts = []
for i in range(0, 41):
    u = i / 40.0; x = cx0 + (cx1 - cx0) * u
    if u <= 0.62: v = 0.18 + 0.72 * (u / 0.62) ** 1.4 + r.uniform(-0.025, 0.025)
    else: v = 0.9 - 1.0 * ((u - 0.62) / 0.38) ** 0.7 + r.uniform(-0.02, 0.02)
    y = cy1 - (cy1 - cy0) * v; pts.append((x, y))
for a, b in zip(pts, pts[1:]):
    col = (60, 240, 110, 255) if a[0] <= cx0 + (cx1 - cx0) * 0.62 else (255, 50, 40, 255)
    d.line([a, b], fill=col, width=16)
    d.ellipse([b[0] - 8, b[1] - 8, b[0] + 8, b[1] + 8], fill=col)
# a big red arrow head at the end of the plunge
ex, ey = pts[-1]; d.polygon([(ex - 55, ey - 60), (ex + 40, ey - 75), (ex - 5, ey + 40)], fill=(255, 50, 40, 255))
glow = ln.filter(ImageFilter.GaussianBlur(10)); ln2 = Image.alpha_composite(glow, ln); ln2.save(os.path.join(OUT, "board_line.png"))

# ---- price boxes (bottom strip of the board)
def price(txt, col, up):
    p = Image.new("RGB", (W, 200), (10, 9, 12)); d = ImageDraw.Draw(p)
    d.text((W / 2 - 70, 100), txt, font=font("ROCKEB.TTF", 130), fill=col, anchor="mm")
    tx = W - 190
    if up: d.polygon([(tx, 150), (tx + 120, 150), (tx + 60, 50)], fill=col)
    else: d.polygon([(tx, 50), (tx + 120, 50), (tx + 60, 150)], fill=col)
    return led_dots(p)
price("$97 7/8", (70, 240, 110), True).save(os.path.join(OUT, "price_up.png"))
price("$2 1/8", (255, 50, 40), False).save(os.path.join(OUT, "price_down.png"))

# ---- a stack of share certificates held in his arms (RGBA card)
cert = Image.open(os.path.join(HERE, "tex", "cert_0.png")).convert("RGB")
sw, sh = 700, 820; st = Image.new("RGBA", (sw, sh), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
r = random.Random(9); n = 16
for k in range(n):   # edges of the stack, bottom up, a little skewed
    y = sh - 60 - k * 22; x = 60 + r.uniform(-14, 14)
    d.rounded_rectangle([x, y - 26, x + 560, y], 6, fill=(236, 226, 196, 255), outline=(40, 30, 24, 255), width=5)
    d.line([x + 20, y - 13, x + 540, y - 13], fill=(200, 186, 150, 255), width=2)
top = cert.resize((580, 400)); tw = Image.new("RGBA", (600, 420), (40, 30, 24, 255)); tw.paste(top, (10, 10))
tw = tw.rotate(4, expand=True, resample=Image.BICUBIC)
st.alpha_composite(tw, (40, max(0, sh - 60 - n * 22 - 420 + 30)))
st.save(os.path.join(OUT, "cert_stack.png"))

# ---- EXIT sign
ex = Image.new("RGB", (600, 220), (150, 14, 12)); d = ImageDraw.Draw(ex)
d.rectangle([8, 8, 592, 212], outline=(255, 220, 200), width=8)
d.text((300, 112), "EXIT", font=font("ROCKEB.TTF", 150), fill=(255, 236, 220), anchor="mm"); ex.save(os.path.join(OUT, "exit_sign.png"))

# ---- the street outside the door: bright, blown-out daylight with a hint of facades and a cab
st2 = Image.new("RGB", (800, 1000), (255, 246, 222)); d = ImageDraw.Draw(st2)
for i, (x0, x1, c) in enumerate(((0, 260, (236, 206, 170)), (280, 560, (222, 196, 168)), (580, 800, (240, 214, 182)))):
    d.rectangle([x0, 80 + 40 * (i % 2), x1, 760], fill=c)
    for wy in range(140 + 40 * (i % 2), 700, 90):
        for wx in range(x0 + 25, x1 - 40, 70): d.rectangle([wx, wy, wx + 38, wy + 55], fill=(200, 210, 224))
d.rectangle([0, 760, 800, 1000], fill=(214, 206, 196)); d.rectangle([120, 700, 470, 860], fill=(246, 200, 40)); d.rectangle([160, 640, 420, 720], fill=(236, 190, 36))
st2 = st2.filter(ImageFilter.GaussianBlur(6)); st2.save(os.path.join(OUT, "street.png"))
print("painted", sorted(os.listdir(OUT)))

# ---- the money sack (painted: burlap gradient, sheen, tied neck, a big $; ink outline)
import numpy as np
S_ = 800; sk = Image.new("RGBA", (S_, S_), (0, 0, 0, 0))
mask = Image.new("L", (S_, S_), 0); dm = ImageDraw.Draw(mask)
dm.ellipse([110, 250, 690, 770], fill=255)                                   # the belly
dm.polygon([(300, 300), (500, 300), (450, 170), (350, 170)], fill=255)       # the neck
dm.polygon([(330, 175), (250, 60), (330, 110), (400, 40), (470, 110), (550, 60), (470, 175)], fill=255)   # the ruffled top
yy, xx = np.mgrid[0:S_, 0:S_].astype(np.float32)
shade = np.clip(1.0 - 0.55 * ((xx - 330) ** 2 + (yy - 420) ** 2) ** 0.5 / 520.0, 0.35, 1.0)
base = np.array([196, 156, 96], np.float32); col = base[None, None, :] * shade[:, :, None]
r = np.random.RandomState(3); weave = 1.0 + 0.06 * np.sin(xx * 0.9) * np.sin(yy * 0.9) + 0.04 * r.rand(S_, S_)
col = np.clip(col * weave[:, :, None], 0, 255).astype(np.uint8)
img = Image.fromarray(np.dstack([col, np.array(mask)]).astype(np.uint8), "RGBA")
sh = Image.new("RGBA", (S_, S_), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh); ds.ellipse([190, 330, 330, 520], fill=(255, 236, 200, 90))
img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(25)))
d = ImageDraw.Draw(img)
d.text((410, 540), "$", font=font("ROCKEB.TTF", 300), fill=(40, 110, 50, 255), anchor="mm", stroke_width=10, stroke_fill=(24, 20, 30, 255))
d.line([(335, 178), (465, 178)], fill=(120, 60, 30, 255), width=26)          # the tie rope
d.line([(335, 178), (465, 178)], fill=(24, 20, 30, 255), width=4)
edge = mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(9))
ink = Image.new("RGBA", (S_, S_), (27, 22, 34, 255)); img.paste(ink, (0, 0), edge)
for (x0, y0) in ((380, 80), (420, 60)):   # bills poking out of the top
    pass
img.save(os.path.join(OUT, "sack.png")); print("sack painted")
