#!/usr/bin/env bash
# Shared runner setup for GitHub Actions Ubuntu runners:
#   1. Installs ffmpeg, fontconfig + Liberation/DejaVu fonts, and headless X11/GL libs required by Blender.
#   2. Prepares /opt/winfonts and runs ci/linux_compat.py on the checked-out kit.
set -euo pipefail
cd "$(dirname "$0")/.."

sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends \
  ca-certificates curl xz-utils procps \
  ffmpeg fontconfig fonts-dejavu-core fonts-dejavu-extra fonts-liberation fonts-noto-core \
  libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 \
  libsm6 libice6 libxcursor1 libxinerama1 libxrandr2 libgl1 libegl1 libgomp1 >/dev/null

fc-cache -f >/dev/null
WINFONTS_DIR="${WINFONTS:-/opt/winfonts}"
sudo mkdir -p "$WINFONTS_DIR"
sudo chown -R "$(id -u):$(id -g)" "$WINFONTS_DIR"

PY_CMD="${BLENDER_PY:-python3}"
"$PY_CMD" ci/linux_compat.py --kit kit --fonts "$WINFONTS_DIR"
