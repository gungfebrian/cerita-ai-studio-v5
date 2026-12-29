#!/usr/bin/env bash
# CERITA-AI · ONE-TIME RUNPOD GPU ENVIRONMENT BOOTSTRAP (LINUX CUDA)
# Jalankan SEKALI di dalam Pod RunPod (image rekomendasi: runpod/pytorch:* ubuntu CUDA).
# Semua tool dipasang ke `/workspace/cerita-ai-env` (Network Volume) sehingga sesi berikutnya
# langsung siap pakai dalam < 5 detik tanpa install ulang!
set -euo pipefail

ENV_ROOT="/workspace/cerita-ai-env"
BLENDER_VER="5.3.1"
BLENDER_DIR="${ENV_ROOT}/blender-${BLENDER_VER}"
VENV_DIR="${ENV_ROOT}/venv"

mkdir -p "${ENV_ROOT}" "/workspace/Cerita-AI"

echo "=== [1/5] Install system dependencies (Headless EGL/Cycles + FFmpeg + Fonts) ==="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
  curl wget xz-utils rsync ffmpeg git \
  libegl1 libgl1 libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 \
  libxkbcommon0 libsm6 libice6 libgomp1 libfontconfig1 \
  fonts-liberation fonts-dejavu-core

echo "=== [2/5] Install Blender ${BLENDER_VER} Linux x64 to persistent ${BLENDER_DIR} ==="
if [ ! -x "${BLENDER_DIR}/blender" ]; then
  TAR_URL="https://download.blender.org/release/Blender5.3/blender-${BLENDER_VER}-linux-x64.tar.xz"
  TMP_TAR="/tmp/blender-${BLENDER_VER}.tar.xz"
  echo "Downloading ${TAR_URL} ..."
  curl -fL --retry 3 -o "${TMP_TAR}" "${TAR_URL}"
  mkdir -p "${BLENDER_DIR}"
  tar -xf "${TMP_TAR}" --strip-components=1 -C "${BLENDER_DIR}"
  rm -f "${TMP_TAR}"
else
  echo "Blender ${BLENDER_VER} already installed at ${BLENDER_DIR}."
fi
"${BLENDER_DIR}/blender" --version | head -n 2

echo "=== [3/5] Create persistent Python venv (${VENV_DIR}) for TTS + Whisper + Pillow ==="
if [ ! -x "${VENV_DIR}/bin/python3" ]; then
  python3 -m venv --system-site-packages "${VENV_DIR}"
fi
"${VENV_DIR}/bin/pip" install --quiet --upgrade pip
"${VENV_DIR}/bin/pip" install --quiet \
  edge-tts faster-whisper Pillow soundfile scipy numpy huggingface_hub

echo "=== [4/5] Optional VoxCPM2 check ==="
if ! "${VENV_DIR}/bin/python3" -c "import voxcpm" 2>/dev/null; then
  "${VENV_DIR}/bin/pip" install --quiet voxcpm || echo "[WARN] pip voxcpm unavailable on PyPI; install from repo if needed."
fi

echo "=== [5/5] Write persistent activation helper (${ENV_ROOT}/activate.sh) ==="
cat > "${ENV_ROOT}/activate.sh" <<'EOF'
export CERITA_ENV_ROOT="/workspace/cerita-ai-env"
export PATH="${CERITA_ENV_ROOT}/blender-5.3.1:${CERITA_ENV_ROOT}/venv/bin:${PATH}"
export HF_HOME="/workspace/cerita-ai-env/hf-cache"
export TORCH_HOME="/workspace/cerita-ai-env/torch-cache"
mkdir -p "${HF_HOME}" "${TORCH_HOME}"
EOF

chmod +x "${ENV_ROOT}/activate.sh"
source "${ENV_ROOT}/activate.sh"
echo ""
echo "=== BOOTSTRAP COMPLETE ==="
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
echo "Blender: $(which blender)"
echo "Python : $(which python3)"
echo "FFmpeg : $(ffmpeg -version | head -n 1)"
