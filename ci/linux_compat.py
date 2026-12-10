#!/usr/bin/env python3
"""Make the Windows-authored Cartoon Shorts Kit run cleanly on Linux CI runners (GitHub Actions Ubuntu).

Runs in place on the runner's checked-out working tree:
  1. Rewrites hard-coded Windows cartoon-kit root paths to the real kit folder with POSIX slashes.
  2. Rewrites hard-coded Windows Fonts folder paths (including ffmpeg-escaped drive colons) to --fonts DIR,
     creating exact-named symlinks for every Windows font via fontconfig (fc-match).
  3. Strips UTF-8 BOM headers (kit2/rick10.py, kit2/rick10_cast.py) so AST/linters/importers work uniformly.
  4. Upgrades OPTIX-only Cycles GPU blocks so Cycles auto-detects available hardware GPUs
     (OPTIX -> CUDA -> HIP -> ONEAPI -> METAL) and falls back cleanly to CPU on CPU-only GitHub Actions runners
     (or when CYCLES_DEVICE=CPU / --cpu is passed), while preserving 100% of the flicker-lock settings.
  5. Upgrades paint_faces subprocess python lookup so isolated subprocesses work whether 'python' or 'python3' is active.
  6. Adds Linux process-tree support (pgrep / kill) to render/watchdog.py alongside Windows tasklist / taskkill.

Usage:
  python3 ci/linux_compat.py --kit kit --fonts /opt/winfonts
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys

FONT_MAP = {
    "arial.ttf": "Liberation Sans:style=Regular",
    "arialbd.ttf": "Liberation Sans:style=Bold",
    "ariblk.ttf": "DejaVu Sans:style=Bold",
    "consola.ttf": "Liberation Mono:style=Regular",
    "consolab.ttf": "Liberation Mono:style=Bold",
    "georgiai.ttf": "Liberation Serif:style=Italic",
    "GARA.TTF": "Liberation Serif:style=Regular",
    "GARABD.TTF": "Liberation Serif:style=Bold",
    "ROCK.TTF": "Liberation Serif:style=Regular",
    "ROCKB.TTF": "Liberation Serif:style=Bold",
    "ROCKEB.TTF": "DejaVu Serif:style=Bold",
    "PLAYBILL.TTF": "DejaVu Serif Condensed:style=Bold",
    "SHOWG.TTF": "DejaVu Sans:style=Bold",
    "arabic_bold.ttf": "Noto Sans Arabic:style=Bold",
    "arabic_reg.ttf": "Noto Sans Arabic:style=Regular",
}
FALLBACK = "DejaVu Sans:style=Bold"

ROOT_RE = re.compile(r"C:[\\/]" + r"cartoon-kit((?:[\\/][\w.\-]+)*)")
FONT_RE = re.compile(r"C(?:\\\\)?:/" + r"Windows/Fonts/")
FONT_NAME_RE = re.compile(r"[A-Za-z0-9_]+\.(?:ttf|TTF|otf)")

# Auto GPU -> CPU fallback snippet for Cycles (keeps exact flicker-lock determinism).
SETS_GPU_TARGET = '''    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
        for d in pr.devices: d.use = True
    except Exception as e: print("gpu", e)'''

SETS_GPU_REPLACEMENT = '''    sc.render.engine = "CYCLES"
    _force_cpu = os.environ.get("CYCLES_DEVICE", "").upper() == "CPU" or "--cpu" in sys.argv
    _has_gpu = False
    if not _force_cpu:
        try:
            pr = bpy.context.preferences.addons["cycles"].preferences
            _req = os.environ.get("CYCLES_DEVICE", "").upper()
            _backends = (_req,) if _req in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL") else ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")
            for _bt in _backends:
                try:
                    pr.compute_device_type = _bt; pr.get_devices()
                    _gdevs = [d for d in pr.devices if d.type != "CPU"]
                    if _gdevs:
                        for d in pr.devices: d.use = (d.type != "CPU")
                        _has_gpu = True; break
                except Exception:
                    continue
        except Exception as e:
            print("gpu", e)
    sc.cycles.device = "GPU" if _has_gpu else "CPU"'''

SHOTR_GPU_TARGET = '''try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices: d.use = True
except Exception as e: print("gpu", e)
sc.cycles.device = "GPU"'''

SHOTR_GPU_REPLACEMENT = '''_force_cpu = os.environ.get("CYCLES_DEVICE", "").upper() == "CPU" or "--cpu" in sys.argv
_has_gpu = False
if not _force_cpu:
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        _req = os.environ.get("CYCLES_DEVICE", "").upper()
        _backends = (_req,) if _req in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL") else ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")
        for _bt in _backends:
            try:
                pr.compute_device_type = _bt; pr.get_devices()
                if any(d.type != "CPU" for d in pr.devices):
                    for d in pr.devices: d.use = (d.type != "CPU")
                    _has_gpu = True; break
            except Exception:
                continue
    except Exception as e:
        print("gpu", e)
sc.cycles.device = "GPU" if _has_gpu else "CPU"'''

WATCHDOG_WIN_TARGET = '''def blender_pids():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    return [int(l.split('","')[1]) for l in out.splitlines() if l.startswith('"blender.exe"')]


def kill_tree(pid):
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)'''

WATCHDOG_CROSS_REPLACEMENT = '''def blender_pids():
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq blender.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
        return [int(l.split('","')[1]) for l in out.splitlines() if l.startswith('"blender.exe"')]
    out = subprocess.run(["pgrep", "-x", "blender"], capture_output=True, text=True).stdout
    return [int(x) for x in out.split() if x.isdigit() and int(x) != os.getpid()]


def kill_tree(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    else:
        import signal
        try: os.kill(pid, signal.SIGKILL)
        except OSError: pass'''


def fc_match(pattern):
    try:
        out = subprocess.run(["fc-match", "-f", "%{file}", pattern], capture_output=True, text=True, check=True).stdout
        return out.strip() or None
    except Exception:
        return None


def normalize_newlines_match(text, target, replacement):
    """Apply block replacement preserving either CRLF or LF line endings."""
    if target in text:
        return text.replace(target, replacement)
    target_crlf = target.replace("\n", "\r\n")
    if target_crlf in text:
        return text.replace(target_crlf, replacement.replace("\n", "\r\n"))
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kit", required=True)
    ap.add_argument("--fonts", required=True)
    ap.add_argument("--skip-fonts", action="store_true", help="skip fc-match symlink creation (dry/offline check)")
    a = ap.parse_args()
    kit = pathlib.Path(a.kit).resolve()
    fonts = pathlib.Path(a.fonts).resolve()

    wanted = set(FONT_MAP)
    changed = 0
    for p in sorted(kit.rglob("*.py")):
        raw = p.read_bytes()
        had_bom = raw.startswith(b"\xef\xbb\xbf")
        try:
            s = raw.decode("utf-8-sig") if had_bom else raw.decode("utf-8")
        except UnicodeDecodeError:
            print("skip (not utf8):", p)
            continue
        if p.name == "set_root.py":
            continue
        t = ROOT_RE.sub(lambda m: kit.as_posix() + m.group(1).replace("\\", "/"), s)
        if FONT_RE.search(t):
            wanted.update(FONT_NAME_RE.findall(t))
            t = FONT_RE.sub(fonts.as_posix() + "/", t)

        # Cycles GPU/CPU auto-detection
        t = normalize_newlines_match(t, SETS_GPU_TARGET, SETS_GPU_REPLACEMENT)
        t = normalize_newlines_match(t, SHOTR_GPU_TARGET, SHOTR_GPU_REPLACEMENT)

        # Subprocess Python lookup inside Blender (toonrig.py / r5lib_flood.py)
        if 'def paint_faces(toons, frames, python="python"):' in t:
            t = t.replace(
                'def paint_faces(toons, frames, python="python"):\n',
                'def paint_faces(toons, frames, python=None):\n    import shutil as _sh; python = python or os.environ.get("KIT_PYTHON") or _sh.which("python") or _sh.which("python3") or sys.executable\n',
            ).replace(
                'def paint_faces(toons, frames, python="python"):\r\n',
                'def paint_faces(toons, frames, python=None):\r\n    import shutil as _sh; python = python or os.environ.get("KIT_PYTHON") or _sh.which("python") or _sh.which("python3") or sys.executable\r\n',
            )
        if 'def paint_faces_r6(toons, frames, python="python"):' in t:
            t = t.replace(
                'def paint_faces_r6(toons, frames, python="python"):\n',
                'def paint_faces_r6(toons, frames, python=None):\n    import shutil as _sh; python = python or os.environ.get("KIT_PYTHON") or _sh.which("python") or _sh.which("python3") or sys.executable\n',
            ).replace(
                'def paint_faces_r6(toons, frames, python="python"):\r\n',
                'def paint_faces_r6(toons, frames, python=None):\r\n    import shutil as _sh; python = python or os.environ.get("KIT_PYTHON") or _sh.which("python") or _sh.which("python3") or sys.executable\r\n',
            )

        # Cross-platform watchdog
        if p.name == "watchdog.py":
            t = normalize_newlines_match(t, WATCHDOG_WIN_TARGET, WATCHDOG_CROSS_REPLACEMENT)

        if t != s or had_bom:
            p.write_bytes(t.encode("utf-8"))
            changed += 1
    print(f"linux_compat: updated {changed} files (root -> {kit}, fonts -> {fonts})")

    if a.skip_fonts:
        return
    fonts.mkdir(parents=True, exist_ok=True)
    missing = []
    for name in sorted(wanted):
        target = fc_match(FONT_MAP.get(name, FALLBACK)) or fc_match(FALLBACK)
        if not target:
            missing.append(name)
            continue
        link = fonts / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(target)
        print(f"  font {name:14s} -> {target}")
    if missing:
        print("linux_compat: ERROR no font found for", missing, "(install fonts-dejavu-core fonts-liberation)")
        sys.exit(1)


if __name__ == "__main__":
    main()
