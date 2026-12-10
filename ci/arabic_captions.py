#!/usr/bin/env python3
"""Burn Rick-style 1-2 word Arabic (or English) captions into vertical short MP4s.

Measured Rick's Clips caption specs (SKILL.md Phase 7 & references/research.md + world.md):
  - 1-2 punchy words at a time (short Arabic prepositions/particles auto-attach to the next word)
  - Bold white fill (#FFFFFF) + thick dark ink outline (#141018) + subtle shadow
  - Horizontally centered at ~70-71.7% screen height (PlayRes 1080x1920, Alignment=2, MarginV=540)
  - Full Arabic cursive shaping + RTL BiDi via libass (HarfBuzz + FriBidi), with automatic
    Pillow + arabic_reshaper + python-bidi fallback if libass is unavailable.

Usage:
  # Burn captions from words.json onto an entire reel or a single section (using --t-offset):
  python3 ci/arabic_captions.py --words story/words.json --in-mp4 raw.mp4 --out-mp4 captioned.mp4
  python3 ci/arabic_captions.py --words story/words.json --t-offset 14.50 --in-mp4 sec2.mp4 --out-mp4 sec2_cap.mp4
  # Or from an SRT file:
  python3 ci/arabic_captions.py --srt story/captions.srt --in-mp4 raw.mp4 --out-mp4 captioned.mp4
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "kit" / "rick-match"))
import arabic_util as AU  # noqa: E402

AR_ATTACH_WORDS = {
    "في", "من", "على", "إلى", "الى", "عن", "مع", "يا", "ما", "لا", "لم", "لن", "لو",
    "كل", "بس", "ده", "دي", "اللي", "كان", "كانت", "هو", "هي", "إن", "ان", "أن",
    "و", "ثم", "أو", "او", "بل", "قد", "هل", "كم", "أي", "اي", "زي", "قبل", "بعد",
    "تحت", "فوق", "بين", "عند", "مش", "مو", "غير",
}
AR_DIACRITICS = re.compile(r"[\u064B-\u065F\u0670\u0640]")


def _clean_token(w):
    return AR_DIACRITICS.sub("", re.sub(r"[^\w\u0600-\u06FF]", "", w)).strip()


def group_words(words, t_offset=0.0, clip_dur=None, max_words=2, max_chars=16):
    """Slice words to [t_offset, t_offset + clip_dur] and group into 1-2 punchy caption events."""
    sliced = []
    t_end_limit = (t_offset + clip_dur + 0.05) if clip_dur is not None else 1e9
    for item in words:
        w = str(item["w"]).strip()
        if not w:
            continue
        s = float(item["s"]) - t_offset
        e = float(item["e"]) - t_offset
        if e <= 0.01 or s >= t_end_limit:
            continue
        s = max(0.0, s)
        if clip_dur is not None:
            e = min(clip_dur, e)
        if e - s < 0.03:
            e = s + 0.08
        sliced.append({"w": w, "s": s, "e": e})

    groups = []
    i = 0
    while i < len(sliced):
        cur = sliced[i]
        tok = _clean_token(cur["w"])
        should_join = False
        if i + 1 < len(sliced) and max_words >= 2:
            nxt = sliced[i + 1]
            gap = nxt["s"] - cur["e"]
            combined_text = cur["w"] + " " + nxt["w"]
            if gap < 0.20 and len(combined_text) <= max_chars:
                if tok in AR_ATTACH_WORDS or len(tok) <= 2 or (cur["e"] - cur["s"]) < 0.16:
                    should_join = True
        if should_join:
            nxt = sliced[i + 1]
            groups.append({"text": cur["w"] + " " + nxt["w"], "s": cur["s"], "e": max(nxt["e"], cur["s"] + 0.14)})
            i += 2
        else:
            groups.append({"text": cur["w"], "s": cur["s"], "e": max(cur["e"], cur["s"] + 0.10)})
            i += 1

    # Prevent overlapping timestamps and close tiny micro-gaps (< 0.06s) so captions don't strobe
    for k in range(len(groups) - 1):
        gap = groups[k + 1]["s"] - groups[k]["e"]
        if 0 < gap < 0.06:
            groups[k]["e"] = groups[k + 1]["s"]
        elif gap < 0:
            groups[k]["e"] = max(groups[k]["s"] + 0.04, groups[k + 1]["s"])
    return groups


def parse_srt(srt_path):
    raw = pathlib.Path(srt_path).read_text(encoding="utf-8-sig")
    blocks = re.split(r"\r?\n\r?\n+", raw.strip())
    events = []
    ts_re = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    for b in blocks:
        lines = [ln.strip() for ln in b.splitlines() if ln.strip()]
        for idx, ln in enumerate(lines):
            m = ts_re.search(ln)
            if m:
                g = [int(x) for x in m.groups()]
                s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
                e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
                txt = " ".join(lines[idx + 1:]).strip()
                if txt:
                    events.append({"text": txt, "s": s, "e": max(e, s + 0.08)})
                break
    return events


def _ass_time(sec):
    sec = max(0.0, float(sec))
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass(events, ass_path, font_name="Noto Sans Arabic", font_size=112, margin_v=540, pop=True):
    """Write an ASS v4+ script in 1080x1920 virtual space (libass scales cleanly to any actual video resolution)."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: RickAr,{font_name},{font_size},&H00FFFFFF,&H00FFFFFF,&H00181014,&H78000000,-1,0,0,0,100,100,0,0,1,9.5,3.5,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header.strip()]
    for ev in events:
        txt = ev["text"].replace("\\", "").replace("{", "").replace("}", "").replace("\n", "\\N")
        anim = r"{\fscx92\fscy92\t(0,60,\fscx100\fscy100)}" if pop else ""
        lines.append(f"Dialogue: 0,{_ass_time(ev['s'])},{_ass_time(ev['e'])},RickAr,,0,0,0,,{anim}{txt}")
    # UTF-8 BOM ensures libass always treats Arabic text as UTF-8
    pathlib.Path(ass_path).write_bytes(b"\xef\xbb\xbf" + ("\n".join(lines) + "\n").encode("utf-8"))


def probe_video(mp4_path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration",
        "-of", "json", str(mp4_path),
    ], text=True)
    info = json.loads(out)
    st = info["streams"][0]
    dur = float(info.get("format", {}).get("duration", 0.0) or 0.0)
    return int(st["width"]), int(st["height"]), dur


def ffmpeg_has_ass():
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return bool(re.search(r"\bass\b", out))


def burn_with_pillow_fallback(events, in_mp4, out_mp4, font_size_1080=112, margin_v_1080=540):
    """Fallback burner if ffmpeg lacks libass: renders unique RGBA caption PNGs with arabic_reshaper + python-bidi."""
    from PIL import Image, ImageDraw
    w, h, _ = probe_video(in_mp4)
    scale = h / 1920.0
    fsize = max(18, int(round(font_size_1080 * scale)))
    stroke = max(2, int(round(9.5 * scale)))
    shadow_off = max(1, int(round(3.5 * scale)))
    font = AU.arabic_font(fsize, bold=True)
    y_base = int(round(h - margin_v_1080 * scale))

    with tempfile.TemporaryDirectory() as td:
        png_cache = {}
        inputs = ["-i", str(in_mp4)]
        filter_parts = []
        last_v = "0:v"
        idx_in = 1
        for k, ev in enumerate(events):
            txt = ev["text"]
            if txt not in png_cache:
                shaped = AU.shape_arabic(txt)
                im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                dr = ImageDraw.Draw(im)
                bbox = dr.textbbox((0, 0), shaped, font=font, stroke_width=stroke)
                tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                x = (w - tw) // 2 - bbox[0]
                y = y_base - th - bbox[1]
                dr.text((x + shadow_off, y + shadow_off), shaped, font=font, fill=(0, 0, 0, 150),
                        stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
                dr.text((x, y), shaped, font=font, fill=(255, 255, 255, 255),
                        stroke_width=stroke, stroke_fill=(20, 16, 24, 255))
                p = os.path.join(td, f"cap_{len(png_cache):04d}.png")
                im.save(p)
                png_cache[txt] = idx_in
                inputs += ["-i", p]
                idx_in += 1
            in_i = png_cache[txt]
            nxt_v = f"v{k}"
            filter_parts.append(f"[{last_v}][{in_i}:v]overlay=0:0:enable='between(t,{ev['s']:.3f},{ev['e']:.3f})'[{nxt_v}]")
            last_v = nxt_v

        if not filter_parts:
            shutil.copy2(in_mp4, out_mp4)
            return
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", *inputs,
            "-filter_complex", ";".join(filter_parts),
            "-map", f"[{last_v}]", "-map", "0:a?",
            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", str(out_mp4),
        ], check=True)


def burn_captions(in_mp4, out_mp4, words_path="", srt_path="", ass_out="", t_offset=0.0,
                  max_words=2, font_size=112, margin_v=540, pop=True):
    _, _, dur = probe_video(in_mp4)
    if srt_path:
        events = parse_srt(srt_path)
    elif words_path:
        words = json.loads(pathlib.Path(words_path).read_text(encoding="utf-8-sig"))
        events = group_words(words, t_offset=t_offset, clip_dur=dur if dur > 0 else None, max_words=max_words)
    else:
        raise ValueError("Provide either words_path or srt_path")

    if not events:
        shutil.copy2(in_mp4, out_mp4)
        return {"events": 0, "backend": "none"}

    font_path = AU.find_arabic_font_path(bold=True)
    fonts_dir = os.path.dirname(font_path) if font_path else "/usr/share/fonts"
    font_family = "Noto Sans Arabic" if (font_path and "NotoSansArabic" in font_path) else "DejaVu Sans"

    with tempfile.TemporaryDirectory() as td:
        ass_file = ass_out if ass_out else os.path.join(td, "captions.ass")
        write_ass(events, ass_file, font_name=font_family, font_size=font_size, margin_v=margin_v, pop=pop)

        if ffmpeg_has_ass():
            # Copy ASS to temp simple path so ffmpeg filter escaping has zero special-char issues
            tmp_ass = os.path.join(td, "sub.ass")
            if os.path.abspath(ass_file) != os.path.abspath(tmp_ass):
                shutil.copy2(ass_file, tmp_ass)
            esc_ass = tmp_ass.replace("\\", "/").replace(":", "\\:")
            esc_fdir = fonts_dir.replace("\\", "/").replace(":", "\\:")
            subprocess.run([
                "ffmpeg", "-v", "error", "-y", "-i", str(in_mp4),
                "-vf", f"ass=filename='{esc_ass}':fontsdir='{esc_fdir}'",
                "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-movflags", "+faststart", str(out_mp4),
            ], check=True)
            return {"events": len(events), "backend": "libass", "font": font_family}

        burn_with_pillow_fallback(events, in_mp4, out_mp4, font_size_1080=font_size, margin_v_1080=margin_v)
        return {"events": len(events), "backend": "pillow_bidi", "font": font_path}


def main():
    ap = argparse.ArgumentParser(description="Burn Rick-style Arabic/English 1-2 word captions into an MP4")
    ap.add_argument("--in-mp4", required=True)
    ap.add_argument("--out-mp4", required=True)
    ap.add_argument("--words", default="", help="Path to words.json ([{w, s, e}])")
    ap.add_argument("--srt", default="", help="Path to captions.srt")
    ap.add_argument("--ass-out", default="", help="Optional path to save generated .ass subtitle file")
    ap.add_argument("--t-offset", type=float, default=0.0, help="Section start time in seconds on the VO")
    ap.add_argument("--max-words", type=int, default=2, help="Max words per caption card (default: 2)")
    ap.add_argument("--font-size", type=int, default=112, help="Font size in 1080x1920 coordinates (default: 112)")
    ap.add_argument("--margin-v", type=int, default=540, help="Bottom margin in 1080x1920 (540 = ~71.8% screen height)")
    ap.add_argument("--no-pop", action="store_true", help="Disable subtle 60ms scale-in pop per caption")
    a = ap.parse_args()

    info = burn_captions(
        in_mp4=a.in_mp4,
        out_mp4=a.out_mp4,
        words_path=a.words,
        srt_path=a.srt,
        ass_out=a.ass_out,
        t_offset=a.t_offset,
        max_words=a.max_words,
        font_size=a.font_size,
        margin_v=a.margin_v,
        pop=not a.no_pop,
    )
    print("arabic_captions:", json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
