"""Arabic RTL text shaping & font helper for Pillow sign painters (tex_paint*.py) and overlays.

Why this is needed:
  Pillow's default bitmap/TrueType renderer without libraqm draws Arabic letters disconnected and left-to-right.
  `shape_arabic(text)` uses `arabic_reshaper` + `python-bidi` so any `ImageDraw.text((x, y), shape_arabic("سوق الماشية"), font=arabic_font(96))`
  renders crisp, connected, right-to-left Arabic everywhere (Linux CI runners, Windows, macOS).
"""
import os
import re
import subprocess

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")

FONT_CANDIDATES_BOLD = (
    "/opt/winfonts/arabic_bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
)


def has_arabic(text):
    return bool(text and ARABIC_RE.search(str(text)))


def shape_arabic(text):
    """Return visually connected & BiDi-ordered string ready for Pillow ImageDraw.text()."""
    s = str(text)
    if not has_arabic(s):
        return s
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        reshaped = arabic_reshaper.reshape(s)
        return get_display(reshaped)
    except ImportError:
        return s


def find_arabic_font_path(bold=True):
    for p in FONT_CANDIDATES_BOLD:
        if os.path.exists(p):
            return p
    style = "Bold" if bold else "Regular"
    for fam in ("Noto Sans Arabic", "Noto Naskh Arabic", "DejaVu Sans"):
        try:
            out = subprocess.run(
                ["fc-match", "-f", "%{file}", f"{fam}:style={style}"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            if out and os.path.exists(out):
                return out
        except Exception:
            continue
    return None


def arabic_font(size=72, bold=True):
    from PIL import ImageFont
    fp = find_arabic_font_path(bold=bold)
    if fp:
        return ImageFont.truetype(fp, int(size))
    return ImageFont.load_default()
