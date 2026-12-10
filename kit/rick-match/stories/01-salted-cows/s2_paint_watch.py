"""S2 v2 (ACTING_PLAN_V1 s2): the buyer's gold pocket watch (open, with a short swinging chain) -> tex/s2/watch.png.
Pivot for the card: the chain's end (top), uv (0.5, 0.97). 0.16 m tall."""
import os, math
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex", "s2")
INK = (27, 22, 34, 255)
def outline(im, px_=5):
    a = im.split()[3]; big = a.filter(ImageFilter.MaxFilter(px_ * 2 + 1)); o = Image.new("RGBA", im.size, INK); o.putalpha(big)
    o.alpha_composite(im); return o
W, H = 240, 400; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
GOLD, GOLD_D, GOLD_L = (214, 164, 46, 255), (150, 104, 26, 255), (255, 232, 150, 255)
# chain: links from the top down to the bow
for k in range(9):
    y = 14 + k * 17; x = 120 + 10 * math.sin(k * 0.9)
    if k % 2: d.ellipse([x - 7, y - 10, x + 7, y + 10], outline=GOLD, width=5)
    else: d.ellipse([x - 10, y - 6, x + 10, y + 6], outline=GOLD, width=5)
d.ellipse([104, 162, 136, 192], outline=GOLD, width=8)          # the bow
d.rectangle([110, 186, 130, 204], fill=GOLD)                      # the crown
d.ellipse([20, 196, 220, 396], fill=GOLD_D)                       # case
d.ellipse([28, 202, 212, 386], fill=GOLD)
d.ellipse([44, 218, 196, 370], fill=(250, 244, 224, 255))        # face
for i in range(12):                                               # hour ticks
    a = i * math.pi / 6; r0, r1 = 62, 70 if i % 3 else 56
    d.line([(120 + r0 * math.sin(a), 294 - r0 * math.cos(a)), (120 + r1 * math.sin(a), 294 - r1 * math.cos(a))], fill=INK, width=5 if i % 3 == 0 else 3)
d.line([(120, 294), (120 + 30 * math.sin(2.1), 294 - 30 * math.cos(2.1))], fill=INK, width=7)   # hands at ten past...
d.line([(120, 294), (120 + 50 * math.sin(-0.5), 294 - 50 * math.cos(-0.5))], fill=INK, width=5)
d.ellipse([113, 287, 127, 301], fill=INK)
d.arc([34, 208, 206, 380], 200, 250, fill=GOLD_L, width=7)        # sheen
im = outline(im.crop(im.getbbox()), 4); im.save(os.path.join(OUT, "watch.png")); print("watch.png", im.size)
