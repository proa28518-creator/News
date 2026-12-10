#!/usr/bin/env bash
# Install Blender (Linux x64) + all Python packages the kit needs inside Blender's bundled Python.
# Usage: ci/install_blender.sh [version: 5.3 | 5.3.1] [install_dir: /opt/blender]
# Idempotent & cache-friendly: if <install_dir>/blender and python deps exist, finishes in <1s.
set -euo pipefail
VER="${1:-5.3}"
DIR="${2:-/opt/blender}"
PKGS="pillow scipy opencv-python-headless matplotlib requests soundfile arabic-reshaper python-bidi"

if [[ ! -x "$DIR/blender" ]]; then
  MAJMIN="$(echo "$VER" | cut -d. -f1-2)"
  BASE="https://download.blender.org/release/Blender${MAJMIN}"
  if [[ "$VER" =~ ^[0-9]+\.[0-9]+$ ]]; then
    FILE="$(curl -fsSL "$BASE/" | grep -oE "blender-${MAJMIN//./\\.}\.[0-9]+-linux-x64\.tar\.xz" | sort -uV | tail -1 || true)"
  else
    FILE="blender-${VER}-linux-x64.tar.xz"
  fi
  if [[ -z "${FILE:-}" ]]; then
    echo "::error::No Linux build found for Blender $VER at $BASE/"
    exit 1
  fi
  echo "Downloading $BASE/$FILE ..."
  sudo mkdir -p "$DIR"
  sudo chown -R "$(id -u):$(id -g)" "$DIR"
  curl -fL --retry 5 --retry-delay 5 -o /tmp/blender.tar.xz "$BASE/$FILE"
  tar -xJf /tmp/blender.tar.xz -C "$DIR" --strip-components=1
  rm -f /tmp/blender.tar.xz
fi

PY="$(ls -d "$DIR"/*/python/bin/python3* 2>/dev/null | grep -E 'python3(\.[0-9]+)?$' | head -1)"
if [[ -z "$PY" ]]; then
  echo "::error::Blender bundled Python not found under $DIR"
  exit 1
fi
PY_BIN_DIR="$(dirname "$PY")"

if ! "$PY" -c "import PIL, scipy, cv2, numpy, matplotlib, requests, soundfile, arabic_reshaper, bidi" 2>/dev/null; then
  echo "Installing Python packages into Blender Python ($PY) ..."
  "$PY" -m ensurepip --upgrade >/dev/null 2>&1 || true
  "$PY" -m pip install --no-cache-dir --upgrade pip >/dev/null
  "$PY" -m pip install --no-cache-dir $PKGS
fi

# Ensure both `python` and `python3` exist in Blender's python/bin so `python -I` subprocesses work everywhere.
[[ -e "$PY_BIN_DIR/python3" ]] || ln -sf "$(basename "$PY")" "$PY_BIN_DIR/python3"
[[ -e "$PY_BIN_DIR/python" ]]  || ln -sf "$(basename "$PY")" "$PY_BIN_DIR/python"

sudo ln -sf "$DIR/blender" /usr/local/bin/blender
"$DIR/blender" --version | head -1
"$PY" -I -c "import PIL, scipy, cv2, numpy, matplotlib; print('Blender Python (-I) ready:', numpy.__version__, PIL.__version__, cv2.__version__)"

if [[ -n "${GITHUB_PATH:-}" ]]; then
  echo "$DIR" >> "$GITHUB_PATH"
  echo "$PY_BIN_DIR" >> "$GITHUB_PATH"
fi
if [[ -n "${GITHUB_ENV:-}" ]]; then
  echo "BLENDER=$DIR/blender" >> "$GITHUB_ENV"
  echo "BLENDER_PY=$PY" >> "$GITHUB_ENV"
  echo "KIT_PYTHON=$PY" >> "$GITHUB_ENV"
fi
