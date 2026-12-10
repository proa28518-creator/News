"""X-ray anatomy, ANIMATED (2026-12-04, user on the reel: "you used the old xray clip" - he had seen the anatomical demo frame
(xray_anatomy_demo.py) and wants it in the reel). Same anatomical panel (skeleton, lungs, heart, trachea, the four-part
stomach) laid into the X-ray screen of every frame of xray v6, animated to v6's own beats:
  SALT  f100-131: salt grains travel down the gullet and pile up white in the bottom of the rumen
  WATER f132-186: a blue stream runs down the gullet, the rumen fills (waterline rises), bubbles rise
  80 LBS f187+  : full rumen, the water sloshes
The screen is found in every frame (it slides in from the right and out to the left), the gauge stays on top.
python -I xray_anatomy_anim.py SRC_DIR OUT_DIR  (540x960 or 1080x1920 frames; frames without the screen are copied)"""
import os, shutil
import numpy as np, cv2
import sys, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

X0, Y0, W, H = 50, 345, 400, 275          # the screen's inner rect in the 540x960 frame
S = 6                                      # drawn at 6x, then shrunk (clean anti-aliased lines)


def P(x, y): return (x * S, y * S)


def bez(pts, n=24):
    """a smooth curve through control points (Catmull-Rom)"""
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    out.append(pts[-1]); return out


def layer(): return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))


def poly(d, pts, fill, smooth=True, outline=None, w=1.0):
    q = bez(pts + [pts[0]], 10) if smooth else pts
    d.polygon([P(*p) for p in q], fill=fill)
    if outline: d.line([P(*p) for p in q] + [P(*q[0])], fill=outline, width=int(w * S), joint="curve")


def line(d, pts, fill, w, smooth=True):
    q = bez(pts, 12) if smooth and len(pts) > 2 else pts
    d.line([P(*p) for p in q], fill=fill, width=max(1, int(w * S)), joint="curve")
    for p in (q[0], q[-1]):
        r = w * S / 2; d.ellipse([p[0] * S - r, p[1] * S - r, p[0] * S + r, p[1] * S + r], fill=fill)


def bone(d, a, b, w0, w1, fill, knob=1.25):
    """a long bone: shaft tapering w0 -> w1 with rounded knobbly ends"""
    ax, ay = a; bx, by = b; L = math.hypot(bx - ax, by - ay); ux, uy = (bx - ax) / L, (by - ay) / L; nx, ny = -uy, ux
    pts = [(ax + nx * w0 / 2, ay + ny * w0 / 2), (bx + nx * w1 / 2, by + ny * w1 / 2), (bx - nx * w1 / 2, by - ny * w1 / 2), (ax - nx * w0 / 2, ay - ny * w0 / 2)]
    # waisted shaft
    mx, my = (ax + bx) / 2, (ay + by) / 2; wm = min(w0, w1) * 0.72
    pts = [pts[0], (mx + nx * wm / 2, my + ny * wm / 2), pts[1], pts[2], (mx - nx * wm / 2, my - ny * wm / 2), pts[3]]
    d.polygon([P(*p) for p in bez(pts + [pts[0]], 8)], fill=fill)
    for (cx, cy), w in (((ax, ay), w0), ((bx, by), w1)):
        r = w * knob / 2 * S; d.ellipse([cx * S - r, cy * S - r, cx * S + r, cy * S + r], fill=fill)


def ell(d, cx, cy, rx, ry, fill, outline=None, w=1.0):
    d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=fill, outline=outline, width=int(w * S) if outline else 0)


def glow(img, r, k=1.0):
    g = img.filter(ImageFilter.GaussianBlur(r * S))
    if k != 1.0:
        a = g.getchannel("A").point(lambda v: min(255, int(v * k))); g.putalpha(a)
    return g


# ------------------------------------------------------------------ screen background: deep navy with a fine grid
bg = Image.new("RGBA", (W * S, H * S), (5, 14, 34, 255)); dg = ImageDraw.Draw(bg)
for gx in range(0, W + 1, 20): dg.line([P(gx, 0), P(gx, H)], fill=(16, 42, 84, 255), width=S // 2)
for gy in range(0, H + 1, 20): dg.line([P(0, gy), P(W, gy)], fill=(16, 42, 84, 255), width=S // 2)

# ------------------------------------------------------------------ the body: a translucent blue silhouette with a rim
BODY = [(12, 128), (16, 113), (30, 100), (46, 86), (60, 78), (78, 80), (100, 74), (128, 64), (170, 66), (220, 73), (262, 74),
        (298, 70), (330, 76), (352, 86), (364, 106), (364, 140), (356, 166), (346, 178), (338, 196), (330, 220), (332, 248),
        (330, 262), (310, 264), (312, 236), (308, 214), (300, 196), (286, 194), (250, 200), (210, 202), (170, 196),
        (150, 196), (146, 222), (140, 250), (142, 263), (122, 264), (124, 238), (124, 206), (118, 184), (110, 164),
        (96, 150), (72, 150), (50, 152), (30, 152), (14, 146)]
body = layer(); db = ImageDraw.Draw(body)
poly(db, BODY, (40, 110, 210, 92))
# far legs (a step apart), dimmer
far = layer(); dfar = ImageDraw.Draw(far)
poly(dfar, [(158, 190), (170, 196), (166, 226), (162, 252), (166, 263), (148, 264), (150, 240), (152, 214)], (40, 110, 210, 60))
poly(dfar, [(282, 192), (300, 196), (300, 222), (294, 250), (298, 263), (280, 264), (282, 236), (286, 214)], (40, 110, 210, 60))
# tail
line(db, [(352, 84), (366, 104), (370, 150), (368, 196), (366, 214)], (40, 110, 210, 92), 6)
ell(db, 366, 222, 6, 12, (60, 130, 220, 110))
# horn + ear
line(db, [(62, 80), (67, 72), (60, 66), (52, 65)], (40, 110, 210, 110), 6)
poly(db, [(72, 86), (92, 82), (100, 90), (86, 96)], (40, 110, 210, 92))
sil = Image.alpha_composite(far, body)
amask = sil.getchannel("A").point(lambda v: 255 if v > 0 else 0)
edge = ImageChops.subtract(amask, amask.filter(ImageFilter.MinFilter(9)))
rim = Image.new("RGBA", sil.size, (130, 210, 255, 0)); rim.putalpha(edge.point(lambda v: int(v * 0.85)))

# ------------------------------------------------------------------ organs (behind the bones)
org = layer(); do = ImageDraw.Draw(org)
# lungs: pink, filling the top of the chest behind the shoulder
# (drawn per frame: they breathe)
# diaphragm: the dome between chest and belly
line(do, [(236, 92), (214, 120), (200, 160), (190, 192)], (190, 230, 255, 150), 1.6)
# heart: low in the chest between the front legs, apex down and back
# (drawn per frame: it beats)
line(do, [(166, 146), (164, 132), (176, 118), (200, 112)], (240, 70, 90, 200), 3)            # aorta arching back
line(do, [(158, 148), (150, 136)], (120, 120, 255, 200), 2.6)                              # vena cava
# trachea: ringed tube down the bottom of the neck into the chest
TR = [(58, 138), (80, 138), (104, 130), (130, 118), (150, 106)]
line(do, TR, (170, 220, 255, 150), 4.2)
for t in range(14):
    q = bez(TR, 12)[int(t * (len(bez(TR, 12)) - 1) / 13)]; ell(do, q[0], q[1], 2.4, 2.4, None, (220, 240, 255, 170), 0.5)
# liver (on the far side, behind the diaphragm), faint
poly(do, [(204, 108), (226, 102), (238, 120), (232, 156), (214, 170), (200, 150)], (150, 40, 50, 95))
# gut behind the rumen: coiled intestines in the rear of the belly
for i, (cx, cy) in enumerate([(300, 132), (318, 146), (296, 160), (320, 172), (304, 182), (336, 150), (338, 172), (284, 176)]):
    ell(do, cx, cy, 11, 8, (240, 150, 160, 70), (255, 190, 200, 120), 0.9)
# omasum: round and leafy (the "book"), right of the reticulum
ell(do, 240, 168, 15, 13, (200, 120, 230, 170), (230, 180, 255, 220), 1.0)
for k in range(7):
    a = -1.2 + k * 0.4; line(do, [(240, 168), (240 + 13 * math.cos(a), 168 + 11 * math.sin(a))], (240, 200, 255, 200), 0.6, smooth=False)
# abomasum: the true stomach, long along the floor of the belly
poly(do, [(206, 186), (230, 180), (262, 182), (290, 188), (296, 196), (270, 199), (236, 198), (210, 196)], (255, 170, 70, 190))
# reticulum: front of the rumen against the diaphragm, honeycomb
poly(do, [(196, 150), (212, 138), (226, 146), (228, 170), (216, 184), (200, 180), (192, 166)], (120, 200, 255, 160))
for hx in range(196, 228, 6):
    for hy in range(144, 184, 6):
        ell(do, hx + (3 if (hy // 6) % 2 else 0), hy, 2.2, 2.2, None, (210, 240, 255, 150), 0.4)

# the rumen: the big first stomach filling the left of the belly - the WATER is here
ru = layer(); dr = ImageDraw.Draw(ru)
RUMEN = [(222, 96), (262, 86), (306, 90), (336, 104), (344, 134), (338, 168), (318, 190), (282, 196), (246, 194), (228, 178),
         (224, 150), (230, 128), (240, 118), (226, 110)]
poly(dr, RUMEN, (30, 60, 120, 120), outline=(170, 225, 255, 230), w=1.6)
rmask = ru.getchannel("A").point(lambda v: 255 if v > 0 else 0)
# dorsal / ventral sac groove
line(dr, [(230, 150), (270, 146), (312, 150), (340, 140)], (170, 225, 255, 120), 0.9)
# gullet: mouth -> along the neck above the windpipe -> through the chest -> into the reticulum/rumen (water inside it)
GUL = [(20, 140), (40, 132), (70, 128), (100, 120), (128, 108), (160, 104), (196, 112), (214, 128), (222, 142)]
# ------------------------------------------------------------------ the skeleton
B = (236, 246, 255, 240); Bd = (180, 205, 240, 200); Bf = (200, 220, 250, 120)   # bone, bone shade, far-side bone
sk = layer(); ds = ImageDraw.Draw(sk)
# skull: cranium at the poll, orbit, long face to the muzzle; nasal bone; premaxilla; horn core
poly(ds, [(62, 84), (68, 96), (66, 110), (56, 118), (40, 126), (22, 134), (14, 132), (16, 124), (30, 110), (46, 94)], B)
ell(ds, 52, 100, 6.5, 6, (5, 14, 34, 255), Bd, 1.0)                                         # orbit
line(ds, [(18, 125), (44, 104), (58, 90)], Bd, 0.9)                                         # nasal line
line(ds, [(62, 82), (66, 74), (60, 68), (54, 67)], B, 3.0)                                    # horn core, curving forward
# lower jaw (mandible) with the ramus up to the joint below the ear, and the teeth
poly(ds, [(16, 138), (30, 136), (50, 132), (62, 124), (66, 108), (70, 110), (70, 128), (62, 140), (40, 146), (20, 146)], B)
for i in range(6): ell(ds, 32 + i * 5, 136, 1.8, 2.2, Bd)                                    # cheek teeth
line(ds, [(14, 136), (18, 140)], (255, 255, 255, 255), 1.6, smooth=False)                    # incisors
# neck: 7 cervical vertebrae, dipping low through the neck in an S
CERV = [(72, 104), (82, 112), (92, 118), (102, 121), (112, 120), (121, 114), (128, 106)]
for i, (cx, cy) in enumerate(CERV):
    poly(ds, [(cx - 6, cy - 4.5), (cx + 5.5, cy - 5), (cx + 6.5, cy + 3.5), (cx - 5.5, cy + 4.5)], B, smooth=False); ell(ds, cx + 6, cy, 1.8, 3.2, Bd)
    if i > 0: line(ds, [(cx, cy - 3), (cx + 1, cy - 7 - i * 0.6)], Bd, 1.2, smooth=False)   # small spines
# thoracic (13): bodies along the top of the chest, the tall withers spines up to the back line
T_X = [132 + i * 8.6 for i in range(13)]
def t_y(x): return 96 - 4 * math.sin((x - 132) / 120 * math.pi * 0.5)
for i, x in enumerate(T_X):
    y = t_y(x); poly(ds, [(x - 3.8, y - 2.8), (x + 3.8, y - 2.8), (x + 3.8, y + 2.8), (x - 3.8, y + 2.8)], B, smooth=False)
    top = 66 + (0 if i < 3 else (i - 2) * 0.9) + (2 if i == 0 else 0)
    hgt = y - top
    line(ds, [(x, y - 2), (x - 3.5 + i * 0.25, y - hgt)], B, 2.0 if i < 5 else 1.6, smooth=False)   # spinous processes lean back
# lumbar (6): short wide spines and the long transverse wings
L_X = [246 + i * 8.4 for i in range(6)]
for x in L_X:
    y = 91; poly(ds, [(x - 3.8, y - 3), (x + 3.8, y - 3), (x + 3.8, y + 3), (x - 3.8, y + 3)], B, smooth=False)
    line(ds, [(x, y - 3), (x + 1, 77)], B, 2.2, smooth=False); line(ds, [(x - 2, y + 1), (x + 3, y + 5)], Bd, 1.0, smooth=False)
# sacrum (fused) and the tail vertebrae
poly(ds, [(296, 86), (330, 84), (342, 90), (330, 95), (298, 95)], B)
for x in range(300, 336, 8): line(ds, [(x, 86), (x + 1, 80)], B, 1.6, smooth=False)
TAIL = bez([(344, 90), (360, 104), (368, 140), (367, 180), (365, 212)], 10)
for k in range(1, 20):
    p = TAIL[int(k * (len(TAIL) - 1) / 20)]; r = 2.8 - k * 0.11; ell(ds, p[0], p[1], r, r * 1.3, B)
# ribs (13): from each thoracic vertebra, curving down and back; first ribs short to the breastbone, last ones floating
STERN = [(126, 170), (140, 180), (156, 187), (172, 191), (190, 193)]
for i, x in enumerate(T_X):
    y = t_y(x) + 2; u = i / 12
    yb = 172 + 14 * math.sin(min(1.0, u * 1.6) * math.pi * 0.5) - 52 * max(0.0, u - 0.55) ** 1.6   # ventral end height
    xb = x + 14 + 26 * u                                                                         # it slopes back as it goes down
    ctrl = [(x, y), (x + 10 + 10 * u, y + 0.35 * (yb - y)), (xb + 3, y + 0.75 * (yb - y)), (xb, yb)]
    line(ds, ctrl, B if i < 12 else Bd, 1.9 - 0.045 * i)
    if i < 9:   # costal cartilage curving forward to the breastbone
        sp = STERN[min(4, (i * 5) // 9)]
        line(ds, [(xb, yb), ((xb + sp[0]) / 2 + 2, max(yb, sp[1]) + 3), sp], (170, 215, 255, 150), 1.1)
for (a, b) in zip(STERN, STERN[1:]): bone(ds, a, b, 3.4, 3.4, B, knob=1.0)
# shoulder blade (scapula), slanted down and forward over the first ribs, with its spine ridge
poly(ds, [(114, 70), (150, 74), (142, 98), (134, 130), (126, 140), (120, 134), (118, 110)], (236, 246, 255, 215))
line(ds, [(134, 76), (130, 104), (127, 134)], Bd, 1.4)
# near front leg: humerus, elbow, radius, knee (carpus), cannon, pasterns, two-toed hoof
bone(ds, (127, 140), (140, 176), 7, 6, B)
ell(ds, 148, 174, 3.4, 3.0, B)                                                                # olecranon (point of the elbow)
bone(ds, (139, 178), (133, 226), 5.6, 5.0, B)
for k in range(3): ell(ds, 133, 229 + k * 2.6, 3.4, 1.4, Bd)                                  # carpal bones
bone(ds, (133, 236), (132, 252), 4.0, 4.4, B)
bone(ds, (132, 253), (130, 259), 3.6, 3.2, B)
poly(ds, [(124, 258), (138, 258), (140, 264), (122, 264)], (255, 255, 255, 250), smooth=False)
line(ds, [(131, 258), (131, 264)], (5, 14, 34, 255), 0.8, smooth=False)                       # the cleft between the two toes
# far front leg (dimmer, a step behind)
bone(ds, (150, 142), (160, 178), 6, 5, Bf); bone(ds, (160, 179), (158, 226), 5, 4.4, Bf); bone(ds, (158, 232), (158, 252), 3.6, 4, Bf)
poly(ds, [(150, 258), (164, 258), (166, 264), (148, 264)], Bf, smooth=False)
# pelvis: the hook bone (ilium wing) up front, the pin bone (ischium) behind, the hip socket between
poly(ds, [(284, 74), (296, 68), (304, 74), (312, 96), (318, 108), (324, 108), (346, 100), (356, 104), (354, 116), (338, 122), (320, 126), (310, 120), (302, 102), (290, 84)], B)
line(ds, [(300, 74), (312, 100)], Bd, 1.0)
ell(ds, 318, 117, 4.2, 4.2, None, Bd, 1.1)                                                       # the hip socket rim
line(ds, [(326, 112), (348, 108)], Bd, 0.9)                                                       # ischium edge
# near hind leg: femur forward-down to the stifle, kneecap, tibia back to the hock, cannon, hoof
bone(ds, (318, 118), (300, 174), 8, 6.6, B)
ell(ds, 296, 170, 3.0, 4.0, B)                                                                # patella
bone(ds, (302, 178), (322, 222), 6, 5, B)
ell(ds, 328, 216, 4.5, 3.4, B)                                                                # point of the hock (calcaneus)
for k in range(2): ell(ds, 321, 225 + k * 3, 3.6, 1.6, Bd)
bone(ds, (320, 230), (318, 252), 4.2, 4.4, B)
bone(ds, (318, 253), (317, 259), 3.6, 3.2, B)
poly(ds, [(310, 258), (324, 258), (327, 264), (308, 264)], (255, 255, 255, 250), smooth=False)
line(ds, [(317.5, 258), (317.5, 264)], (5, 14, 34, 255), 0.8, smooth=False)
# far hind leg
bone(ds, (306, 120), (288, 176), 7, 6, Bf); bone(ds, (290, 179), (300, 222), 5, 4.4, Bf); bone(ds, (298, 230), (294, 252), 3.8, 4, Bf)
poly(ds, [(286, 258), (300, 258), (302, 264), (284, 264)], Bf, smooth=False)


STATIC0 = layer()   # v2: the cow on its own (transparent), so it can breathe over the fixed grid
for L_ in (glow(sil, 6, 0.8), sil, glow(rim, 2, 1.4), rim, org, ru): STATIC0 = Image.alpha_composite(STATIC0, L_)
BG0 = bg.copy()
SKL = Image.alpha_composite(glow(sk, 2.2, 1.3), sk)
# labels: small screen type with leader lines
lab = layer(); dl = ImageDraw.Draw(lab)
try: FONT = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", int(8.5 * S))
except Exception: FONT = ImageFont.load_default()
for txt, (tx, ty), (px, py) in [("RUMEN", (248, 44), (288, 112)), ("RETICULUM", (176, 214), (206, 170)),
                                ("OMASUM", (232, 232), (240, 176)), ("ABOMASUM", (240, 248), (262, 192)),
                                ("HEART", (64, 182), (150, 172)), ("LUNGS", (150, 44), (184, 100))]:
    dl.line([P(tx + 2, ty + (0 if ty > py else 8)), P(px, py)], fill=(200, 235, 255, 200), width=int(0.7 * S))
    dl.text(P(tx - 4, ty - (0 if ty > py else 2)), txt, font=FONT, fill=(225, 245, 255, 255))

QG = bez(GUL, 16)
def _ss(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def _gpt(u): return QG[max(0, min(len(QG) - 1, int(u * (len(QG) - 1))))]
SALT_PILE = [(244 + (k * 37) % 92, 186 - ((k * 13) % 9) - (k // 18) * 3) for k in range(40)]

def panel(f):
    """the screen picture for frame f (W x H, RGBA)"""
    img = STATIC0.copy()
    # v2 (freezedetect on the locked shot): the organs live - the lungs breathe, the heart beats, the cow's flank rises
    lv = layer(); dlv = ImageDraw.Draw(lv)
    br = 1.0 + 0.07 * math.sin(f * 2 * math.pi / 40.0)
    def sc_(pts, c, k): return [(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k) for x, y in pts]
    poly(dlv, sc_([(142, 90), (180, 84), (224, 92), (236, 110), (222, 132), (190, 146), (160, 150), (138, 138), (134, 112)], (186, 116), br), (255, 140, 170, 120))
    for i in range(6): line(dlv, sc_([(150 + i * 4, 120), (170 + i * 9, 100 + (i % 3) * 8)], (186, 116), br), (255, 190, 210, 90), 0.8)
    ph_ = (f % 16) / 16.0; hb = 1.0 + 0.16 * math.exp(-((ph_ - 0.1) / 0.07) ** 2) + 0.08 * math.exp(-((ph_ - 0.32) / 0.07) ** 2)
    poly(dlv, sc_([(150, 150), (166, 144), (182, 150), (186, 166), (172, 186), (162, 190), (150, 178), (146, 162)], (166, 168), hb), (240, 50, 70, 225))
    img = Image.alpha_composite(img, lv)
    # water in the rumen
    fill = _ss((f - 134) / 52.0)
    salt_n = int(40 * _ss((f - 108) / 26.0))
    if fill > 0.001:
        WL = 196 - 84 * fill
        wa = layer(); dw_ = ImageDraw.Draw(wa); ph = f * 0.5
        amp = 1.6 + 2.4 * fill
        wave = [(220 + i * 4, WL + amp * math.sin(i * 0.7 + ph) + 0.8 * math.sin(i * 1.9 - 1.3 * ph)) for i in range(33)]
        dw_.polygon([P(*p) for p in wave] + [P(352, 210), P(218, 210)], fill=(40, 150, 255, 210))
        dw_.line([P(*p) for p in wave], fill=(235, 250, 255, 255), width=int(1.6 * S))
        for k in range(9):   # bubbles rising through the water
            bx = 236 + (k * 41) % 100; per = 30 + (k * 7) % 14; by = 194 - ((f * 1.1 + k * 17) % per) / per * (194 - WL)
            if by > WL + 3: ell(dw_, bx, by, 1.4 + (k % 3) * 0.6, 1.4 + (k % 3) * 0.6, None, (220, 245, 255, 230), 0.7)
        wa.putalpha(ImageChops.multiply(wa.getchannel("A"), rmask))
        img = Image.alpha_composite(img, glow(wa, 3, 0.9)); img = Image.alpha_composite(img, wa)
    # the salt pile on the rumen floor (stays visible under the water)
    if salt_n:
        sp = layer(); dsp = ImageDraw.Draw(sp)
        for (sx, sy) in SALT_PILE[:salt_n]: poly(dsp, [(sx - 2, sy), (sx, sy - 2.4), (sx + 2.2, sy - 0.4), (sx + 0.6, sy + 1.6)], (250, 252, 255, 245), smooth=False)
        sp.putalpha(ImageChops.multiply(sp.getchannel("A"), rmask)); img = Image.alpha_composite(img, glow(sp, 1.2, 1.2)); img = Image.alpha_composite(img, sp)
    # the gullet and what runs down it
    gl = layer(); dgl = ImageDraw.Draw(gl)
    line(dgl, GUL, (150, 220, 255, 200), 5.2); line(dgl, GUL, (20, 60, 120, 230), 3.4)
    if 100 <= f <= 132:     # salt grains travelling down
        for k in range(8):
            u = ((f - 100) * 0.045 + k / 8.0) % 1.0
            if (f - 100) * 0.045 + k / 8.0 < 0.0: continue
            p = _gpt(u); poly(dgl, [(p[0] - 1.8, p[1]), (p[0], p[1] - 2), (p[0] + 1.8, p[1]), (p[0], p[1] + 1.8)], (255, 255, 255, 255), smooth=False)
    if 128 <= f <= 190:     # the water stream: fills along the gullet, runs, then thins out
        head_u = min(1.0, (f - 128) / 6.0); tail_u = max(0.0, (f - 184) / 6.0)
        seg = [q for i, q in enumerate(QG) if tail_u <= i / (len(QG) - 1) <= head_u]
        if len(seg) > 1:
            dgl.line([P(*q) for q in seg], fill=(40, 150, 255, 240), width=int(3.4 * S), joint="curve")
            for k in range(10):   # glints moving down the stream
                u = ((f * 0.06) + k / 10.0) % 1.0
                if tail_u <= u <= head_u: p = _gpt(u); ell(dgl, p[0], p[1], 1.0, 1.0, (235, 250, 255, 255))
    img = Image.alpha_composite(img, glow(gl, 2, 1.2)); img = Image.alpha_composite(img, gl)
    img = Image.alpha_composite(img, SKL)
    # the cow breathes: the body swells and settles from its feet (sy), with a slight sway a quarter-cycle behind (sx)
    k_ = 2 * math.pi * f / 36.0; sy = 1.0 + 0.016 * math.sin(k_); sx = 1.0 + 0.008 * math.cos(k_)
    ax, ay = 190 * S, 264 * S
    img = img.transform(img.size, Image.AFFINE, (1 / sx, 0, ax - ax / sx, 0, 1 / sy, ay - ay / sy), resample=Image.BICUBIC)
    out_ = Image.alpha_composite(BG0, img); out_ = Image.alpha_composite(out_, lab)
    return out_.resize((W, H), Image.LANCZOS)

# ------------------------------------------------------------------ find the screen in each frame, composite
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=False)
REF = 160; FR = sorted(x for x in os.listdir(SRC) if x.startswith("f") and x.endswith(".png"))
ref = cv2.imread(os.path.join(SRC, "f%04d.png" % REF)); sc = ref.shape[1] / 540.0
X0s, Y0s, Ws, Hs = int(X0 * sc), int(Y0 * sc), int(W * sc), int(H * sc)
def gold_bars(img_bgr, dy=0):
    """x centres of the screen frame's two vertical gold bars (narrow columns gold over the screen's full height)"""
    b, g_, r = [img_bgr[..., k].astype(np.int16) for k in range(3)]
    gold = (r > 140) & (g_ > 85) & (b < 110) & (r - b > 70)
    band = gold[Y0s + int(0.12 * Hs) + dy: Y0s + int(0.88 * Hs) + dy]
    cols = np.where(band.mean(0) > 0.8)[0]
    if not len(cols): return []
    runs = np.split(cols, np.where(np.diff(cols) > 1)[0] + 1)
    return [float(rn.mean()) for rn in runs if 2 <= len(rn) <= int(30 * sc)]
RB = gold_bars(ref); print("ref gold bars", RB); assert len(RB) == 2, RB
log = []
for fn in FR:
    f = int(fn[1:5]); src = os.path.join(SRC, fn); dst = os.path.join(OUT, fn)
    if not (88 <= f <= 236): shutil.copy(src, dst); continue
    im = cv2.imread(src); gb = gold_bars(im); dy = 0
    pair = [(a, c) for a in gb for c in gb if abs((c - a) - (RB[1] - RB[0])) <= 4]
    if pair: dx = pair[0][0] - RB[0]
    elif len(gb) == 1: dx = (gb[0] - RB[1]) if f < REF else (gb[0] - RB[0])   # slides in from the left (its right bar shows first), out to the right (its left bar stays)
    elif len(gb) > 1: dx = (max(gb) - RB[1]) if f < REF else (min(gb) - RB[0])
    else: shutil.copy(src, dst); log.append((f, None)); continue
    dx = int(round(dx))
    if X0s + dx >= im.shape[1] - 2 or X0s + dx + Ws <= 2: shutil.copy(src, dst); log.append((f, None)); continue
    fr_ = Image.open(src).convert("RGBA"); pn = panel(f).resize((Ws, Hs), Image.LANCZOS)
    layer_ = Image.new("RGBA", fr_.size, (0, 0, 0, 0)); layer_.paste(pn, (X0s + dx, Y0s + dy))
    out = Image.alpha_composite(fr_, layer_)
    # the gauge (top right of the screen) stays on top: its own warm pixels inside its disc
    gm = Image.new("L", fr_.size, 0); ImageDraw.Draw(gm).ellipse([int(360 * sc) + dx, int(270 * sc) + dy, int(500 * sc) + dx, int(410 * sc) + dy], fill=255)
    a = np.asarray(fr_.convert("RGB")).astype(np.int16)
    warm = ((a[..., 0] > 110) & (a[..., 0] > a[..., 2] - 40)).astype(np.uint8) * 255
    gm = ImageChops.multiply(gm, Image.fromarray(warm, "L"))
    out = Image.composite(fr_, out, gm)
    out.convert("RGB").save(dst); log.append((f, dx, [round(x) for x in gb]))
print("\n".join(str(x) for x in log))
