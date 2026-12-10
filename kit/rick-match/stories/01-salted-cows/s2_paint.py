"""S2 (DIRECTION_S2_V1.md s5 items 4-5): paints the new 2D art outside Blender (python s2_paint.py -> tex/s2/).
  sign_final.png / sign_base.png  the "PAY BY THE / POUND!" board face, white-washed planks, the painted FAT black cow.
                                  base = the same board before the late strokes (what the reveal map uncovers)
  sign_time.png                   16-bit reveal map: 0 = painted before S2, else (frame - 36) / 80 = the frame that pixel gets
                                  painted (stroke order for the last letter, P1's dabs, the creeping drips, the cane smudge)
  sign_rough.png                  roughness: wet black paint glossy, red letters semi, white-wash matte
  cane.png / cane_wet.png, wad.png / wad_fan.png, brush_black.png / brush_red.png, broom.png, parasol.png  - held-prop cards
Board art coordinates: u 0..2.2 m (left -> right), v 0..2.6 m (bottom -> top), S px per metre."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "tex", "s2"); os.makedirs(OUT, exist_ok=True)
S = 800; BW, BH = 2.2, 2.6; W, H = int(BW * S), int(BH * S)
F0, F1 = 36.0, 116.0          # time map frame range
def tval(f): return np.maximum(1.0 / 65535, (np.asarray(f, np.float64) - F0) / (F1 - F0))
def px(u, v): return (u * S, (BH - v) * S)
rng = random.Random(7); nrng = np.random.default_rng(7)
FONT = "C:/Windows/Fonts/SHOWG.TTF"

# ---------------------------------------------------------------- planks, white-washed
def board_base():
    a = np.zeros((H, W, 3), np.float32) + np.array([239, 233, 218], np.float32)
    y = np.arange(H)[:, None]; x = np.arange(W)[None, :]
    grain = (np.sin(x / 37.0 + np.sin(y / 23.0) * 2.0) * 0.5 + np.sin(x / 11.0 + y / 300.0) * 0.3)
    a -= (grain[..., None] * 5.0)
    # dry-brush streaks of whitewash (horizontal), a little uneven
    n = nrng.normal(0, 1, (H // 8 + 1, W // 64 + 1)).astype(np.float32)
    n = np.array(Image.fromarray(((n - n.min()) / (np.ptp(n) + 1e-6) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255.0
    a -= (n[..., None] - 0.5) * 18.0
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for k in range(1, 13):   # plank seams every ~0.2 m
        yy = int(k * H / 13 + rng.uniform(-3, 3)); d.line([(0, yy), (W, yy + rng.uniform(-4, 4))], fill=(150, 138, 118), width=5)
        d.line([(0, yy + 4), (W, yy + 4)], fill=(250, 246, 236), width=2)
    for _ in range(14):   # nail heads
        xx, yy = rng.uniform(30, W - 30), int(rng.randint(1, 12) * H / 13) + rng.uniform(-14, 14)
        d.ellipse([xx - 6, yy - 6, xx + 6, yy + 6], fill=(90, 80, 72))
    return im

def rough_mask(mask, amt=3.0, seed=1):
    """brush-lettered edges: the mask's edge pushed in and out by a little noise"""
    r = np.random.default_rng(seed); m = np.asarray(mask, np.float32) / 255.0
    nz = r.normal(0, 1, (mask.size[1] // 14 + 1, mask.size[0] // 14 + 1)).astype(np.float32)
    nz = np.array(Image.fromarray(((nz - nz.min()) / (np.ptp(nz) + 1e-6) * 255).astype(np.uint8)).resize(mask.size, Image.BICUBIC), np.float32) / 255.0
    bl = np.asarray(mask.filter(ImageFilter.GaussianBlur(amt)), np.float32) / 255.0
    out = (bl + (nz - 0.5) * 0.35) > 0.5
    return Image.fromarray((out * 255).astype(np.uint8))

def text_mask(txt, height_m, cu, cv, jit=0.04, seed=3, maxw=2.0):
    """each letter set on its own (slightly uneven baseline, size and lean - a sign painter's hand); the line is then fitted
    into a box height_m tall (at most maxw wide) centred at (cu, cv). Returns the mask and each letter's box on the board."""
    r = random.Random(seed); fs = 400; font = ImageFont.truetype(FONT, fs)
    T = Image.new("L", (fs * (len(txt) + 2), fs * 3), 0); x = fs * 0.5; lb = []
    for ch in txt:
        if ch == " ": x += fs * 0.32; continue
        bb0 = font.getbbox(ch); w = bb0[2] - bb0[0]
        L = Image.new("L", (int(w + fs), int(fs * 1.8)), 0); ImageDraw.Draw(L).text((fs * 0.5 - bb0[0], fs * 0.3), ch, font=font, fill=255)
        L = L.rotate(r.uniform(-4, 4), resample=Image.BICUBIC); s_ = 1.0 + r.uniform(-jit, jit); L = L.resize((int(L.size[0] * s_), int(L.size[1] * s_)), Image.BICUBIC)
        ox = int(x - fs * 0.5 * s_); oy = int(fs * 0.6 + r.uniform(-1, 1) * jit * fs); T.paste(L, (ox, oy), L)
        bb = L.getbbox(); lb.append((ch, (ox + bb[0], oy + bb[1], ox + bb[2], oy + bb[3]))); x += w + fs * 0.07
    bb = T.getbbox(); T = T.crop(bb); k = min(height_m * S / T.size[1], maxw * S / T.size[0])
    T = T.resize((int(T.size[0] * k), int(T.size[1] * k)), Image.LANCZOS)
    cx, cy = px(cu, cv); ox, oy = int(cx - T.size[0] / 2), int(cy - T.size[1] / 2)
    m = Image.new("L", (W, H), 0); m.paste(T, (ox, oy))
    boxes = [(ch, (int(ox + (b[0] - bb[0]) * k), int(oy + (b[1] - bb[1]) * k), int(ox + (b[2] - bb[0]) * k), int(oy + (b[3] - bb[1]) * k))) for ch, b in lb]
    return rough_mask(m, 2.5, seed), boxes

def paint_strokes(im, mask, base_col, n=900, seed=5, lo=-18, hi=18, length=(40, 160), width=(6, 16), curve=0.3):
    """fill the mask with overlapping brush strokes of slightly varied colour (visible brush texture)"""
    r = random.Random(seed); layer = Image.new("RGB", im.size, base_col); d = ImageDraw.Draw(layer)
    bb = mask.getbbox()
    if not bb: return
    for _ in range(n):
        x0, y0 = r.uniform(bb[0], bb[2]), r.uniform(bb[1], bb[3]); a = r.uniform(-0.5, 0.5) + r.choice((0.0, math.pi))
        L_ = r.uniform(*length); w_ = r.uniform(*width); dv = r.randint(lo, hi)
        col = tuple(int(max(0, min(255, c + dv))) for c in base_col)
        pts = [(x0 + math.cos(a + curve * math.sin(t * 3)) * L_ * t, y0 + math.sin(a + curve * math.sin(t * 3)) * L_ * t) for t in np.linspace(0, 1, 8)]
        d.line(pts, fill=col, width=int(w_), joint="curve")
    im.paste(layer, (0, 0), mask)

def ellipse_mask(cu, cv, a, b, wob=0.02, seed=2):
    r = random.Random(seed); m = Image.new("L", (W, H), 0); pts = []
    for i in range(160):
        t = 2 * math.pi * i / 160; k = 1 + wob * math.sin(3 * t + 1.3) + wob * 0.6 * math.sin(7 * t + 0.4)
        pts.append(px(cu + a * k * math.cos(t), cv + b * k * math.sin(t)))
    ImageDraw.Draw(m).polygon(pts, fill=255); return m

# ---------------------------------------------------------------- the board
base = board_base(); final = base.copy()
tmap = np.zeros((H, W), np.float32)
rough = np.full((H, W), 0.75, np.float32)
RED = (200, 40, 30); BLACK = (20, 18, 20)
BELLY = (1.1, 1.156, 0.90, 0.74)
# the fat cow: belly, tiny legs, tail, the head at right with a big grin, white patches on its back (away from the centre)
bm = ellipse_mask(*BELLY)
legs = Image.new("L", (W, H), 0); dl = ImageDraw.Draw(legs)
for lu in (0.55, 0.82, 1.38, 1.66):
    x0, y0 = px(lu - 0.06, 0.52); x1, y1 = px(lu + 0.06, 0.36); dl.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=255)
dl.line([px(0.22, 1.45), px(0.12, 1.62), px(0.2, 1.75), px(0.1, 1.85)], fill=255, width=16, joint="curve")   # curly tail
dl.ellipse([*px(0.03, 1.9), *px(0.17, 1.78)], fill=255)
head = Image.new("L", (W, H), 0); dh = ImageDraw.Draw(head)
dh.ellipse([*px(1.78, 1.86), *px(2.22, 1.36)], fill=255)                     # head
dh.polygon([px(1.83, 1.80), px(1.70, 1.99), px(1.92, 1.86)], fill=255)        # ear / horn stubs
dh.polygon([px(2.15, 1.82), px(2.26, 2.0), px(2.08, 1.88)], fill=255)
body = Image.fromarray(np.maximum(np.maximum(np.asarray(bm), np.asarray(legs)), np.asarray(head)))
body = rough_mask(body, 2.0, 11)
paint_strokes(base, body, BLACK, n=2600, seed=5, lo=-6, hi=22, length=(80, 260), width=(10, 26), curve=0.5)
paint_strokes(final, body, BLACK, n=2600, seed=5, lo=-6, hi=22, length=(80, 260), width=(10, 26), curve=0.5)
rough[np.asarray(body) > 128] = 0.12
for im in (base, final):
    d = ImageDraw.Draw(im)
    for (cu, cv, ru, rv) in ((0.62, 1.70, 0.13, 0.08), (0.90, 1.80, 0.09, 0.05), (1.52, 1.74, 0.11, 0.07), (0.35, 1.25, 0.06, 0.10)):   # back patches (>= 0.55 m from the centre)
        d.ellipse([*px(cu - ru, cv + rv), *px(cu + ru, cv - rv)], fill=(240, 236, 226))
    d.ellipse([*px(1.94, 1.74), *px(2.04, 1.62)], fill=(250, 250, 245)); d.ellipse([*px(1.97, 1.70), *px(2.02, 1.65)], fill=(10, 10, 10))   # googly eye
    d.ellipse([*px(2.06, 1.76), *px(2.16, 1.64)], fill=(250, 250, 245)); d.ellipse([*px(2.09, 1.72), *px(2.14, 1.67)], fill=(10, 10, 10))
    d.ellipse([*px(2.08, 1.55), *px(2.26, 1.42)], fill=(232, 150, 150))   # muzzle
    d.arc([*px(1.90, 1.62), *px(2.20, 1.38)], 20, 160, fill=(250, 250, 245), width=10)   # the big grin
    for k in range(5): d.line([px(1.95 + k * 0.05, 1.47), px(1.95 + k * 0.05, 1.43)], fill=(20, 18, 20), width=3)
for (cu, cv, ru, rv) in ((0.62, 1.70, 0.13, 0.08), (0.90, 1.80, 0.09, 0.05), (1.52, 1.74, 0.11, 0.07), (0.35, 1.25, 0.06, 0.10)):
    x0, y0 = px(cu - ru, cv + rv); x1, y1 = px(cu + ru, cv - rv); rough[int(y0):int(y1), int(x0):int(x1)] = 0.6
# wet sheen streaks on the belly: lighter strokes where the brush left a ridge (they take the key's specular)
sh = Image.new("L", (W, H), 0); ds = ImageDraw.Draw(sh)
for k in range(9):
    t0 = rng.uniform(2.3, 3.0); cu, cv, a_, b_ = BELLY
    pts = [px(cu + a_ * 0.82 * math.cos(t0 + s * 0.5), cv + b_ * 0.82 * math.sin(t0 + s * 0.5)) for s in np.linspace(0, 1, 8)]
    ds.line(pts, fill=255, width=rng.randint(8, 18), joint="curve")
for im in (base, final): im.paste(Image.new("RGB", (W, H), (58, 56, 62)), (0, 0), sh.filter(ImageFilter.GaussianBlur(5)))
# lettering
top_m, top_boxes = text_mask("PAY BY THE", 0.42, 1.1, 2.235, seed=3, maxw=2.04)
bot_m, bot_boxes = text_mask("POUND!", 0.32, 1.1, 0.19, seed=4, maxw=2.0)
lastE = [b for ch, b in top_boxes if ch == "E"][-1]
# the E of THE is P2's: everything in its box is revealed by a sweeping stroke f44 -> f58 (left to right, the end bar last)
Em = Image.new("L", (W, H), 0); Em.paste(top_m.crop(lastE), lastE[:2]); topA = Image.fromarray(np.where(np.asarray(Em) > 0, 0, np.asarray(top_m)).astype(np.uint8))
paint_strokes(base, topA, RED, n=700, seed=8, lo=-14, hi=14, length=(30, 110), width=(6, 14))
paint_strokes(final, top_m, RED, n=900, seed=8, lo=-14, hi=14, length=(30, 110), width=(6, 14))
paint_strokes(base, bot_m, RED, n=700, seed=9, lo=-14, hi=14, length=(30, 110), width=(6, 14))
paint_strokes(final, bot_m, RED, n=700, seed=9, lo=-14, hi=14, length=(30, 110), width=(6, 14))
rough[np.asarray(top_m) > 128] = 0.28; rough[np.asarray(bot_m) > 128] = 0.28
x0, y0, x1, y1 = lastE; E = np.asarray(Em) > 128; print("E box", lastE, int(E.sum()), "top boxes", top_boxes)
yy, xx = np.mgrid[0:H, 0:W]
# stroke order inside the E: the spine top -> bottom (f44-49), then the three bars left -> right (f49-58, the bottom bar last)
spine = E & (xx < x0 + (x1 - x0) * 0.33)
tt = np.where(spine, 44 + 5 * (yy - y0) / max(1, y1 - y0), 49 + 9 * ((xx - x0) / max(1, x1 - x0)) * 0.6 + 9 * 0.4 * ((yy - y0) / max(1, y1 - y0)))
tmap[E] = tval(tt[E])
# P1's dabs on "BY" (the middle word, so both painters stand at the board's right half and can reach the right edge for
# the peek): 7 little red dabs that land one by one (3 frames per stroke) f38-56
pay = [b for ch, b in top_boxes if ch == "B"] + [[b for ch, b in top_boxes if ch == "Y"][-1]]
pay = pay + pay[:1]
d = ImageDraw.Draw(final); dm = Image.new("L", (W, H), 0); ddm = ImageDraw.Draw(dm)
for k in range(7):
    bx = pay[k % 3]; cx, cy = rng.uniform(bx[0] + 10, bx[2] - 10), rng.uniform(bx[1] + 10, bx[3] - 10); r_ = rng.uniform(14, 22)
    ddm.ellipse([cx - r_, cy - r_ * 0.7, cx + r_, cy + r_ * 0.7], fill=255)
    m1 = Image.new("L", (W, H), 0); ImageDraw.Draw(m1).ellipse([cx - r_, cy - r_ * 0.7, cx + r_, cy + r_ * 0.7], fill=255)
    a1 = np.asarray(m1) > 128; tmap[a1 & (tmap == 0)] = tval(38 + 3 * k)
final.paste(Image.new("RGB", (W, H), (214, 46, 34)), (0, 0), dm)
# drips: from the belly's bottom edge (black) and the letters (red); their lower parts creep 1-2 cm over the section
def drip(im_list, u, v_top, L0, grow, col, w_, f_a=40, f_b=114):
    for im in im_list:
        dd = ImageDraw.Draw(im); x, y = px(u, v_top); y2 = y + (L0 + (grow if im is final else 0.0)) * S
        dd.line([(x, y), (x, y2)], fill=col, width=w_); dd.ellipse([x - w_ * 0.8, y2 - w_ * 0.8, x + w_ * 0.8, y2 + w_ * 0.8], fill=col)
    x, y = px(u, v_top); ya, yb = y + L0 * S, y + (L0 + grow) * S + w_
    sel = (np.abs(xx - x) <= w_ * 0.9) & (yy > ya) & (yy <= yb)
    tmap[sel] = tval(f_a + (f_b - f_a) * np.clip((yy[sel] - ya) / max(1, yb - ya), 0, 1))
for u in (0.42, 0.75, 1.05, 1.62, 1.86):
    import math as _m
    vb = BELLY[1] - BELLY[3] * _m.sqrt(max(0, 1 - ((u - BELLY[0]) / BELLY[2]) ** 2))
    drip([base, final], u, vb + 0.01, rng.uniform(0.04, 0.09), rng.uniform(0.01, 0.02), BLACK, rng.randint(9, 13))
for ch, bx in top_boxes[1:8:2] + bot_boxes[0:5:2]:
    u = (bx[0] + bx[2]) / 2 / S + rng.uniform(-0.03, 0.03); vt = BH - bx[3] / S
    drip([base, final], u, vt + 0.01, rng.uniform(0.02, 0.05), rng.uniform(0.01, 0.02), RED, rng.randint(6, 9))
# the cane's wet dent: a dull smudge ring on the belly at the poke point (u 0.95, v 1.056), painted at f90-91
cxp, cyp = px(0.95, 1.056)
sm = Image.new("L", (W, H), 0); ImageDraw.Draw(sm).ellipse([cxp - 26, cyp - 20, cxp + 26, cyp + 20], outline=255, width=9)
sm = sm.filter(ImageFilter.GaussianBlur(2)); final.paste(Image.new("RGB", (W, H), (70, 66, 70)), (0, 0), sm)
smA = np.asarray(sm) > 40; tmap[smA] = tval(90.5)
ImageDraw.Draw(final).ellipse([cxp - 9, cyp - 7, cxp + 9, cyp + 7], fill=(8, 8, 10)); tmap[(np.hypot(xx - cxp, (yy - cyp) * 1.3) < 9)] = tval(90.5)
base.save(os.path.join(OUT, "sign_base.png")); final.save(os.path.join(OUT, "sign_final.png"))
Image.fromarray((np.clip(tmap, 0, 1) * 65535).astype(np.uint16)).save(os.path.join(OUT, "sign_time.png"))
Image.fromarray((rough * 255).astype(np.uint8)).save(os.path.join(OUT, "sign_rough.png"))
print("sign", W, H, "late pixels", int((tmap > 0).sum()))

# ---------------------------------------------------------------- held-prop cards (ink-outlined, RGBA)
INK = (27, 22, 34, 255)
def ink_img(w, h): return Image.new("RGBA", (w, h), (0, 0, 0, 0))
def outline(im, px_=5):
    a = im.split()[3]; big = a.filter(ImageFilter.MaxFilter(px_ * 2 + 1)); o = Image.new("RGBA", im.size, INK); o.putalpha(big)
    o.alpha_composite(im); return o
# cane: vertical, knob at the top (y 0), tip at the bottom; 0.95 m -> 1000 px
cn = ink_img(90, 1000); d = ImageDraw.Draw(cn)
d.rounded_rectangle([33, 60, 57, 985], radius=12, fill=(70, 40, 24, 255)); d.line([(41, 70), (41, 975)], fill=(110, 70, 44, 255), width=5)
d.ellipse([18, 8, 72, 66], fill=(216, 168, 48, 255)); d.ellipse([30, 16, 46, 32], fill=(255, 236, 170, 255))
d.rectangle([33, 950, 57, 990], fill=(230, 226, 214, 255))
cn = outline(cn, 4); cn.save(os.path.join(OUT, "cane.png"))
cw = cn.copy(); d = ImageDraw.Draw(cw); d.ellipse([22, 950, 70, 999], fill=(16, 14, 16, 255)); d.ellipse([36, 958, 46, 968], fill=(120, 116, 120, 255))
cw.save(os.path.join(OUT, "cane_wet.png"))
# bill wad: fat stack of green bills with a paper band
bill = Image.open(os.path.join(HERE, "tex", "bill.png")).convert("RGBA").resize((300, 129))
wd = ink_img(340, 260)
for k in range(9): wd.alpha_composite(bill.rotate(0, expand=False), (20 + k % 2 * 3, 120 - k * 11))
dd = ImageDraw.Draw(wd); dd.rectangle([140, 18, 190, 250], fill=(240, 226, 190, 255)); dd.line([(140, 18), (140, 250)], fill=INK, width=3); dd.line([(190, 18), (190, 250)], fill=INK, width=3)
wd = outline(wd.crop(wd.getbbox()), 4); wd.save(os.path.join(OUT, "wad.png"))
fan = ink_img(520, 420)
for k, ang in enumerate((-34, -20, -7, 7, 20, 34)):
    b2 = bill.rotate(90 + ang, expand=True, resample=Image.BICUBIC); fan.alpha_composite(b2, (int(260 - b2.size[0] / 2 + ang * 2.2), int(60 + abs(ang) * 1.5)))
fan = outline(fan.crop(fan.getbbox()), 4); fan.save(os.path.join(OUT, "wad_fan.png"))
# brushes (held across the mouth): handle + ferrule + bristles loaded with paint
for nm, col in (("brush_black", (20, 18, 20, 255)), ("brush_red", (200, 40, 30, 255))):
    br = ink_img(460, 110); d = ImageDraw.Draw(br)
    d.rounded_rectangle([10, 40, 300, 70], radius=14, fill=(196, 150, 96, 255)); d.rectangle([290, 30, 340, 80], fill=(160, 160, 166, 255))
    d.polygon([(340, 26), (440, 18), (452, 55), (440, 92), (340, 84)], fill=(150, 110, 60, 255))
    d.polygon([(380, 22), (440, 18), (452, 55), (440, 92), (380, 88)], fill=col)
    outline(br, 4).save(os.path.join(OUT, nm + ".png"))
# broom
bm_ = ink_img(260, 1000); d = ImageDraw.Draw(bm_)
d.rounded_rectangle([118, 0, 142, 700], radius=10, fill=(150, 104, 60, 255))
d.polygon([(100, 690), (160, 690), (240, 990), (20, 990)], fill=(214, 180, 92, 255))
for k in range(18): x_ = 30 + k * 11.5; d.line([(130 + (x_ - 130) * 0.25, 700), (x_, 985)], fill=(170, 136, 60, 255), width=3)
d.rectangle([98, 700, 162, 730], fill=(170, 40, 30, 255))
outline(bm_, 4).save(os.path.join(OUT, "broom.png"))
# parasol: lacy pink canopy seen from the side, on its stick
pa = ink_img(600, 700); d = ImageDraw.Draw(pa)
d.line([(300, 60), (300, 690)], fill=(90, 60, 40, 255), width=12)
d.pieslice([20, 40, 580, 460], 180, 360, fill=(236, 150, 176, 255))
for k in range(9): x_ = 30 + k * 67.5; d.ellipse([x_ - 34, 218, x_ + 34, 262], fill=(246, 230, 236, 255))
for k in range(1, 8): d.line([(300, 40), (20 + k * 70, 240)], fill=(200, 110, 140, 255), width=4)
d.ellipse([288, 28, 312, 52], fill=(240, 220, 170, 255)); d.arc([280, 650, 330, 700], 0, 180, fill=(90, 60, 40, 255), width=10)
outline(pa, 5).save(os.path.join(OUT, "parasol.png"))
# newspaper card (held open)
np_ = Image.open(os.path.join(HERE, "tex", "newspaper.png")).convert("RGBA").resize((440, 560))
outline(np_, 4).save(os.path.join(OUT, "newspaper.png"))
print("props written to", OUT)
