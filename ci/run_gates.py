#!/usr/bin/env python3
"""Post-render merger, MP4 encoder, contact-sheet builder, and quality-gate runner.

Designed for 20-runner GitHub Actions shards + Muse Agent automated build supervision.
Runs all SKILL.md Phase 5 quality gates on merged rendered frames:
  1. Frame completeness & resolution integrity (f%04d.png for every expected frame)
  2. MP4 encoding at 24 fps (optional 24-frame lead-in from previous approved section, optional audio)
  3. Freeze-frame detection (ffmpeg freezedetect=n=0.001:d=0.2 == 0)
  4. Flicker / denoiser boil gate (shimmer.py via f_%04d.png symlink bridge, flat-area p99 < 5.0)
  5. Camera & dead-still motion gate (motion_check.py --plot --csv)
  6. Visual contact sheet (contact_sheet.png with frame numbers stamped)
  7. Machine-readable build_report.json + GitHub Actions Step Summary Markdown for Muse Agent
"""
import argparse
import glob
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal, InvalidOperation

from PIL import Image, ImageDraw


def validate_word_timing(path, duration_seconds):
    """Validate the non-caption timing metadata shape and clip-relative order."""
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError("word timing JSON must be an array of {w,s,e} objects")
    previous_start = -1.0
    previous_end = -1.0
    for idx, row in enumerate(data):
        if not isinstance(row, dict) or not {"w", "s", "e"}.issubset(row):
            raise ValueError(f"word timing row {idx} must contain w, s, and e")
        if not isinstance(row["w"], str) or not row["w"].strip():
            raise ValueError(f"word timing row {idx}: w must be a non-empty string")
        try:
            start, end = float(Decimal(str(row["s"]))), float(Decimal(str(row["e"])))
        except (InvalidOperation, ValueError, TypeError):
            raise ValueError(f"word timing row {idx}: s and e must be finite numbers")
        if not math.isfinite(start) or not math.isfinite(end):
            raise ValueError(f"word timing row {idx}: s and e must be finite numbers")
        if start < 0 or end <= start or end > duration_seconds + 1e-6:
            raise ValueError(f"word timing row {idx}: invalid interval [{start}, {end}] for {duration_seconds}s clip")
        if start < previous_start or start < previous_end:
            raise ValueError(f"word timing row {idx}: timings must be ordered and non-overlapping")
        previous_start, previous_end = start, end
    return {"status": "PASS", "word_count": len(data), "duration_seconds": round(duration_seconds, 3)}


def mp4_video_frame_count(path):
    """Return the decoded frame count reported by ffprobe for the first video stream."""
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
         "-show_entries", "stream=nb_read_frames", "-of", "default=nokey=1:noprint_wrappers=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return int(res.stdout.strip())


def mp4_has_audio(path):
    """Return whether ffprobe reports at least one audio stream."""
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return bool(res.stdout.strip())


def parse_frames(spec):
    out = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return sorted(set(out))


def make_contact_sheet(frame_paths, out_png, max_tiles=36, thumb_w=216):
    if not frame_paths:
        return None
    step = max(1, math.ceil(len(frame_paths) / max_tiles))
    picked = frame_paths[::step]
    if frame_paths[-1] != picked[-1]:
        picked.append(frame_paths[-1])

    first = Image.open(picked[0]).convert("RGB")
    w0, h0 = first.size
    thumb_h = max(64, int(round(thumb_w * h0 / max(1, w0))))
    cols = min(6, len(picked))
    rows = math.ceil(len(picked) / cols)
    sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (18, 16, 22))
    draw = ImageDraw.Draw(sheet)

    for idx, fp in enumerate(picked):
        im = Image.open(fp).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        x = (idx % cols) * thumb_w
        y = (idx // cols) * thumb_h
        sheet.paste(im, (x, y))
        label = os.path.splitext(os.path.basename(fp))[0]
        draw.rectangle([x + 4, y + 4, x + 8 + len(label) * 7, y + 20], fill=(0, 0, 0))
        draw.text((x + 7, y + 6), label, fill=(255, 255, 255))

    sheet.save(out_png)
    return {"tiles": len(picked), "step": step, "resolution": [w0, h0], "sheet_path": str(out_png)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames-dir", required=True, help="Directory containing merged f%04d.png frames")
    ap.add_argument("--frames", required=True, help="Expected frame spec, e.g. 1-228")
    ap.add_argument("--out-dir", required=True, help="Output directory for MP4, contact sheet, plots, report")
    ap.add_argument("--name", default="preview", help="Clip base name (writes <out-dir>/<name>.mp4)")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--lead-in-dir", default="", help="Optional previous approved section frames dir (prepends last 24f)")
    ap.add_argument("--audio", default="", help="Optional audio file (WAV/MP3) to mux")
    ap.add_argument("--word-timing", default="", help="Optional [{w,s,e}] timing JSON for validation/report metadata only; never burns captions")
    ap.add_argument("--words", default=os.environ.get("CAPTION_WORDS", ""), help="Optional words.json to burn Rick-style Arabic/English captions")
    ap.add_argument("--srt", default=os.environ.get("CAPTION_SRT", ""), help="Optional .srt file to burn Rick-style Arabic/English captions")
    ap.add_argument("--t-offset", type=float, default=float(os.environ.get("CAPTION_T_OFFSET", "0")), help="Section start offset in seconds on VO")
    ap.add_argument("--strict-gates", action="store_true", help="Exit non-zero if motion_check or shimmer flags issues")
    ap.add_argument("--strict-freeze", action="store_true", default=True, help="Exit non-zero on freeze frames")
    a = ap.parse_args()

    repo = pathlib.Path(__file__).resolve().parent.parent
    frames_dir = pathlib.Path(a.frames_dir).resolve()
    out_dir = pathlib.Path(a.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if a.audio and (not os.path.isfile(a.audio) or os.path.getsize(a.audio) == 0):
        ap.error(f"requested audio file is missing or empty: {a.audio}")
    if a.word_timing and (not os.path.isfile(a.word_timing) or os.path.getsize(a.word_timing) == 0):
        ap.error(f"requested word timing file is missing or empty: {a.word_timing}")

    expected = parse_frames(a.frames)
    report = {
        "name": a.name,
        "expected_frames_spec": a.frames,
        "expected_count": len(expected),
        "present_count": 0,
        "missing_frames": [],
        "corrupt_frames": [],
        "resolution": None,
        "fps": a.fps,
        "duration_seconds": round(len(expected) / a.fps, 3),
        "gates": {},
        "overall_status": "PASS",
    }

    if a.word_timing:
        try:
            report["word_timing"] = {
                "file": os.path.basename(a.word_timing),
                **validate_word_timing(a.word_timing, len(expected) / a.fps),
            }
        except (ValueError, json.JSONDecodeError, OSError) as exc:
            report["word_timing"] = {"file": os.path.basename(a.word_timing), "status": "FAIL", "error": str(exc)}
            report["overall_status"] = "FAIL"
        report["gates"]["word_timing"] = {
            "status": report["word_timing"]["status"],
            "word_count": report["word_timing"].get("word_count"),
            "error": report["word_timing"].get("error"),
        }

    valid_paths = []
    res0 = None
    for f in expected:
        p = frames_dir / f"f{f:04d}.png"
        if not p.exists() or p.stat().st_size == 0:
            report["missing_frames"].append(f)
            continue
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im2:
                if res0 is None:
                    res0 = list(im2.size)
                elif list(im2.size) != res0:
                    report["corrupt_frames"].append({"frame": f, "reason": f"size mismatch {im2.size} != {res0}"})
                    continue
            valid_paths.append(str(p))
        except Exception as exc:
            report["corrupt_frames"].append({"frame": f, "reason": str(exc)})

    report["present_count"] = len(valid_paths)
    report["resolution"] = res0
    frames_ok = not report["missing_frames"] and not report["corrupt_frames"] and len(valid_paths) == len(expected)
    report["gates"]["frames_complete"] = {
        "status": "PASS" if frames_ok else "FAIL",
        "present": len(valid_paths),
        "expected": len(expected),
        "missing_sample": report["missing_frames"][:20],
    }
    if not frames_ok:
        report["overall_status"] = "FAIL"

    # Contact sheet (even if partial, helps debugging!)
    if valid_paths:
        cs_info = make_contact_sheet(valid_paths, out_dir / "contact_sheet.png")
        report["contact_sheet"] = cs_info

    # Encode MP4 via ffconcat
    mp4_path = out_dir / f"{a.name}.mp4"
    if valid_paths:
        lead_paths = []
        if a.lead_in_dir and os.path.isdir(a.lead_in_dir):
            cand = sorted(glob.glob(os.path.join(a.lead_in_dir, "f*.png")))
            lead_paths = cand[-a.fps:]

        all_seq = lead_paths + valid_paths
        concat_txt = out_dir / "_ffconcat.txt"
        with open(concat_txt, "w", encoding="utf-8") as fh:
            for p in all_seq:
                safe_p = p.replace("\\", "/").replace("'", "'\\''")
                fh.write(f"file '{safe_p}'\nduration {1.0 / a.fps:.12f}\n")
            safe_last = all_seq[-1].replace("\\", "/").replace("'", "'\\''")
            fh.write(f"file '{safe_last}'\n")

        silent_mp4 = out_dir / f"_{a.name}_silent.mp4" if a.audio else mp4_path
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos",
            "-r", str(a.fps), "-frames:v", str(len(all_seq)),
            "-c:v", "libx264", "-crf", "18", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(silent_mp4),
        ]
        subprocess.run(cmd, check=True)
        if silent_mp4 != mp4_path:
            subprocess.run([
                "ffmpeg", "-v", "error", "-y",
                "-i", str(silent_mp4), "-i", a.audio,
                "-c:v", "copy", "-af", "apad=pad_dur=0.1", "-c:a", "aac", "-b:a", "192k",
                "-t", f"{len(all_seq) / a.fps:.12f}", "-movflags", "+faststart", str(mp4_path),
            ], check=True)
            silent_mp4.unlink(missing_ok=True)
        concat_txt.unlink(missing_ok=True)
        report["video_file"] = mp4_path.name
        try:
            encoded_frames = mp4_video_frame_count(mp4_path)
            frame_count_ok = encoded_frames == len(all_seq)
            report["gates"]["encoded_frame_count"] = {
                "status": "PASS" if frame_count_ok else "FAIL",
                "actual": encoded_frames,
                "expected": len(all_seq),
            }
        except (subprocess.CalledProcessError, ValueError, OSError) as exc:
            report["gates"]["encoded_frame_count"] = {
                "status": "FAIL", "expected": len(all_seq), "error": str(exc),
            }
            frame_count_ok = False
        if not frame_count_ok:
            report["overall_status"] = "FAIL"

        if a.audio:
            try:
                audio_ok = mp4_has_audio(mp4_path)
                report["gates"]["audio_mux"] = {
                    "status": "PASS" if audio_ok else "FAIL",
                    "source_file": os.path.basename(a.audio),
                    "audio_stream_present": audio_ok,
                }
            except (subprocess.CalledProcessError, OSError) as exc:
                report["gates"]["audio_mux"] = {"status": "FAIL", "source_file": os.path.basename(a.audio), "error": str(exc)}
                audio_ok = False
            if not audio_ok:
                report["overall_status"] = "FAIL"

        # Gate: Freeze detection (SKILL.md Rule 18)
        fz = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", str(mp4_path), "-vf", "freezedetect=n=0.001:d=0.2", "-map", "0:v", "-f", "null", "-"],
            capture_output=True, text=True,
        ).stderr
        freeze_starts = re.findall(r"freeze_start:\s*([\d.]+)", fz)
        freeze_ok = len(freeze_starts) == 0
        report["gates"]["freeze_detect"] = {
            "status": "PASS" if freeze_ok else "FAIL",
            "freeze_count": len(freeze_starts),
            "freeze_starts_s": [float(x) for x in freeze_starts[:10]],
        }
        if not freeze_ok and a.strict_freeze:
            report["overall_status"] = "FAIL"

        # Optional burned-in captions (run AFTER freezedetect so caption pops never hide a frozen 3D frame)
        if (a.words and os.path.isfile(a.words)) or (a.srt and os.path.isfile(a.srt)):
            if str(repo / "ci") not in sys.path:
                sys.path.insert(0, str(repo / "ci"))
            import arabic_captions as AC
            cap_mp4 = out_dir / f"{a.name}_captioned.mp4"
            ass_out = out_dir / f"{a.name}_captions.ass"
            lead_sec = len(lead_paths) / a.fps
            cap_info = AC.burn_captions(
                in_mp4=str(mp4_path),
                out_mp4=str(cap_mp4),
                words_path=a.words if (a.words and os.path.isfile(a.words)) else "",
                srt_path=a.srt if (a.srt and os.path.isfile(a.srt)) else "",
                ass_out=str(ass_out),
                t_offset=max(0.0, a.t_offset - lead_sec),
            )
            report["captioned_video_file"] = cap_mp4.name
            report["captions_info"] = cap_info

    # Gate: Shimmer / Denoiser Boil (SKILL.md Phase 5: shimmer.py globs f_*.png)
    shimmer_script = repo / "kit" / "rick-match" / "world" / "w10_s09" / "shimmer.py"
    if len(valid_paths) >= 3 and shimmer_script.exists():
        with tempfile.TemporaryDirectory() as tmpd:
            for idx, p in enumerate(valid_paths, 1):
                os.symlink(p, os.path.join(tmpd, f"f_{idx:04d}.png"))
            res = subprocess.run([sys.executable, "-I", str(shimmer_script), tmpd], capture_output=True, text=True)
            out_txt = (res.stdout + "\n" + res.stderr).strip()
            m_p99 = re.search(r"FLAT-AREA noise p99\s+([\d.]+)", out_txt)
            p99_val = float(m_p99.group(1)) if m_p99 else None
            shim_ok = res.returncode == 0
            report["gates"]["shimmer_boil"] = {
                "status": "PASS" if shim_ok else "WARN",
                "flat_area_p99": p99_val,
                "limit": 5.0,
                "output": out_txt,
            }
            if not shim_ok and a.strict_gates:
                report["overall_status"] = "FAIL"
    else:
        report["gates"]["shimmer_boil"] = {"status": "SKIPPED", "reason": "needs >= 3 frames"}

    # Gate: Motion Check (SKILL.md Phase 5: motion_check.py)
    motion_script = repo / "kit" / "rick-match" / "tools" / "motion_check.py"
    if len(valid_paths) >= 4 and motion_script.exists():
        cmd = [sys.executable, "-I", str(motion_script), str(frames_dir), "--fps", str(a.fps), "--plot", "--csv"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        out_txt = (res.stdout + "\n" + res.stderr).strip()
        for ext in ("*.png", "*.csv"):
            for artifact in frames_dir.glob(f"*motion*{ext}"):
                shutil.copy2(artifact, out_dir / artifact.name)
        mot_ok = res.returncode == 0
        report["gates"]["motion_check"] = {
            "status": "PASS" if mot_ok else "REVIEW",
            "exit_code": res.returncode,
            "output": out_txt[-4000:],
        }
        (out_dir / "motion_check.txt").write_text(out_txt + "\n", encoding="utf-8")
        if not mot_ok and a.strict_gates:
            report["overall_status"] = "FAIL"
    else:
        report["gates"]["motion_check"] = {"status": "SKIPPED", "reason": "needs >= 4 frames"}

    report_json = out_dir / "build_report.json"
    report_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Build Markdown summary for GitHub Step Summary & Muse Agent
    md = [
        f"## 🎬 Cartoon Short Render Report — `{a.name}` (`{report['overall_status']}`)",
        "",
        f"- **Frames:** `{report['present_count']} / {report['expected_count']}` (`{a.frames}`) at `{a.fps} fps` (`{report['duration_seconds']} s`)",
        f"- **Resolution:** `{res0[0]}x{res0[1]}`" if res0 else "- **Resolution:** `N/A`",
        f"- **Video Artifact:** `{report.get('video_file', 'none')}` | **Contact Sheet:** `contact_sheet.png` | **JSON Report:** `build_report.json`",
        "",
        "| Quality Gate | Status | Details |",
        "|---|---|---|",
    ]
    fc = report["gates"]["frames_complete"]
    if "encoded_frame_count" in report["gates"]:
        encoded = report["gates"]["encoded_frame_count"]
        md.append(f"| Encoded Video Frames | **{encoded['status']}** | `{encoded.get('actual', 'N/A')}/{encoded['expected']}` decoded frames |")
    md.append(f"| Frame Completeness | **{fc['status']}** | `{fc['present']}/{fc['expected']}` present" +
              (f" (missing: `{fc['missing_sample']}`)" if fc["missing_sample"] else "") + " |")
    for gate_name, label in (("audio_mux", "Audio Mux"), ("word_timing", "Word Timing Metadata")):
        if gate_name in report["gates"]:
            gate = report["gates"][gate_name]
            details = gate.get("error", f"words={gate.get('word_count', 'N/A')}; audio stream={gate.get('audio_stream_present', 'N/A')}")
            md.append(f"| {label} | **{gate['status']}** | {details} |")
    if "freeze_detect" in report["gates"]:
        fz_g = report["gates"]["freeze_detect"]
        md.append(f"| Freeze Detect (`>=0.2s`) | **{fz_g['status']}** | `{fz_g['freeze_count']}` freezes `{fz_g['freeze_starts_s']}` |")
    sh_g = report["gates"]["shimmer_boil"]
    md.append(f"| Flicker / Boil (`p99 < 5.0`) | **{sh_g['status']}** | flat-area p99 = `{sh_g.get('flat_area_p99', sh_g.get('reason', 'N/A'))}` |")
    mo_g = report["gates"]["motion_check"]
    md.append(f"| Camera & Motion Check | **{mo_g['status']}** | see `motion_check.txt` / `build_report.json` |")
    if mo_g.get("output"):
        md.extend(["", "<details><summary>Motion Check Output</summary>", "", "```text", mo_g["output"][-2000:], "```", "</details>"])

    md_text = "\n".join(md) + "\n"
    (out_dir / "SUMMARY.md").write_text(md_text, encoding="utf-8")
    print(md_text)

    gh_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if gh_summary:
        with open(gh_summary, "a", encoding="utf-8") as fh:
            fh.write(md_text)

    if report["overall_status"] == "FAIL":
        sys.exit(1)


if __name__ == "__main__":
    main()
