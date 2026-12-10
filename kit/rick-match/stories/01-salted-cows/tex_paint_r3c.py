"""01 salted cows r3c: bunting flag atlas (user 2026-11-29: "I like the pennant string... maybe add more detail onto those").
3 x 2 cells of 512 px, each a sewn cotton pennant design (the triangle shape comes from the mesh UVs): red with a cream hem,
cream with a blue star, blue with a white star, red and white stripes, mustard with a red band, green with cream dots.
Woven cloth texture, stitched hems along the two long edges, sun-faded mottling. PIL only.
python tex_paint_r3c.py -> tex/bunting_atlas.png"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex"); os.makedirs(OUT, exist_ok=True)
C = 512


def star(d, cx, cy, r, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def cell(design, seed):
    r = random.Random(seed); im = Image.new("RGB", (C, C)); d = ImageDraw.Draw(im)
    red, cream, blue, mustard, green = (196, 48, 40), (240, 232, 214), (40, 72, 136), (226, 170, 48), (46, 104, 58)
    tip_y = C; cy = C * 0.36   # the triangle: top edge y=0, tip at (C/2, C); its visual centre ~ a third down
    if design == 0:
        d.rectangle([0, 0, C, C], fill=red); d.rectangle([0, 0, C, 46], fill=cream)
    elif design == 1:
        d.rectangle([0, 0, C, C], fill=cream); star(d, C / 2, cy, 96, blue)
    elif design == 2:
        d.rectangle([0, 0, C, C], fill=blue); star(d, C / 2, cy, 96, cream)
    elif design == 3:
        for k in range(7): d.rectangle([0, k * C / 7, C, (k + 1) * C / 7], fill=red if k % 2 == 0 else cream)
    elif design == 4:
        d.rectangle([0, 0, C, C], fill=mustard); d.rectangle([0, C * 0.22, C, C * 0.36], fill=red)
    else:
        d.rectangle([0, 0, C, C], fill=green)
        for (x, y) in ((C / 2, 110), (C / 2 - 90, 60), (C / 2 + 90, 60), (C / 2, 250), (C / 2 - 50, 180), (C / 2 + 50, 180)):
            d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=cream)
    # stitched hems along both long edges (top corners -> tip) and across the top
    for (x0, y0) in ((0, 0), (C, 0)):
        n = 26
        for k in range(n):
            if k % 2: continue
            t0, t1 = k / n, (k + 0.6) / n; ins = 22 if x0 == 0 else -22
            p0 = (x0 + (C / 2 - x0) * t0 + ins * (1 - t0), y0 + tip_y * t0 + 8); p1 = (x0 + (C / 2 - x0) * t1 + ins * (1 - t1), y0 + tip_y * t1 + 8)
            d.line([p0, p1], fill=(250, 244, 230) if design not in (1,) else (150, 130, 110), width=4)
    for k in range(0, C, 26): d.line([(k, 16), (k + 14, 16)], fill=(70, 50, 40), width=4)
    a = np.asarray(im, float)
    yy, xx = np.mgrid[0:C, 0:C]
    weave = 0.93 + 0.04 * np.sin(xx * 1.9) * np.sin(yy * 1.7) + 0.03 * np.sin(yy * 0.9 + np.sin(xx * 0.05) * 3)   # cotton weave
    fade = np.asarray(Image.fromarray((np.random.default_rng(seed).random((16, 16)) * 255).astype(np.uint8)).resize((C, C), Image.BICUBIC), float) / 255
    a = a * weave[..., None]; a = a * (0.9 + 0.12 * fade[..., None]) + 18 * fade[..., None]   # sun-faded mottling
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


if __name__ == "__main__":
    at = Image.new("RGB", (3 * C, 2 * C))
    for k in range(6): at.paste(cell(k, k + 3), ((k % 3) * C, (k // 3) * C))
    at.save(os.path.join(OUT, "bunting_atlas.png")); print("ok")
