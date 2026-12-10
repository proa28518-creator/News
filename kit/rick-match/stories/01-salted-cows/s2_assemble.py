"""S2 preview assembly: corral S2 f1-38 + town f39-114 -> one numbered folder; contact sheet of every 4th frame.
python s2_assemble.py <corral_dir> <town_dir> <out_dir> <sheet.jpg>"""
import os, sys, shutil
from PIL import Image, ImageDraw
cor, town, out, sheet = sys.argv[1:5]
os.makedirs(out, exist_ok=False)          # never overwrite a render folder
missing = []
for f in range(1, 115):
    src = os.path.join(cor if f <= 38 else town, "f%04d.png" % f)
    if not os.path.exists(src): missing.append(f); continue
    shutil.copy2(src, os.path.join(out, "f%04d.png" % f))
print("missing", missing)
fr = list(range(1, 115, 4))
ims = [Image.open(os.path.join(out, "f%04d.png" % f)).convert("RGB") for f in fr if os.path.exists(os.path.join(out, "f%04d.png" % f))]
w, h = ims[0].size; tw = 180; th = int(h * tw / w); cols = 10; rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * tw, rows * (th + 16)), (20, 20, 20)); d = ImageDraw.Draw(S)
for i, (f, im) in enumerate(zip(fr, ims)):
    x, y = (i % cols) * tw, (i // cols) * (th + 16); S.paste(im.resize((tw, th)), (x, y + 16)); d.text((x + 4, y + 2), "f%d" % f, fill=(255, 255, 0))
S.save(sheet, quality=88); print("sheet", sheet, S.size)
