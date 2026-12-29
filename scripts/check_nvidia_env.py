#!/usr/bin/env python3
"""
CERITA-AI STUDIO V5 · DIAGNOSTIK ENVIRONMENT (NVIDIA WINDOWS/LINUX & MAC)
Jalankan setelah install untuk mengecek semua syarat studio siap 100%:
  python scripts/check_nvidia_env.py
"""
from __future__ import annotations

import glob
import platform
import shutil
import subprocess
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parents[1]


def check(label: str, ok: bool, detail: str) -> None:
    tag = "[ OK ]" if ok else "[MISS]"
    print(f"{tag} {label:26s} | {detail}")


def main() -> None:
    print(f"=== CERITA-AI STUDIO V5 · ENV CHECK ({platform.system()} {platform.machine()}) ===\n")

    # 1. .env
    env_ok = (STUDIO_ROOT / ".env").is_file()
    check(".env config", env_ok, "Ditemukan" if env_ok else "Jalankan: cp .env.nvidia.example .env")

    # 2. NVIDIA GPU
    nv = shutil.which("nvidia-smi")
    if nv:
        try:
            out = subprocess.check_output([nv, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"], text=True).strip()
            check("NVIDIA GPU", True, out)
        except Exception as e:
            check("NVIDIA GPU", False, str(e))
    else:
        check("NVIDIA GPU", False, "nvidia-smi tidak ditemukan (normal jika di Mac)")

    # 3. Blender 5.3+
    bl = shutil.which("blender")
    if not bl and platform.system() == "Windows":
        cands = sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender*\blender.exe"), reverse=True)
        bl = cands[0] if cands else None
    if not bl and platform.system() == "Darwin":
        p = "/Applications/Blender.app/Contents/MacOS/Blender"
        bl = p if Path(p).is_file() else None
    if bl:
        ver = subprocess.check_output([bl, "--version"], text=True).splitlines()[0]
        check("Blender", True, f"{ver} ({bl})")
    else:
        check("Blender", False, "Download Blender 5.3+ dari https://www.blender.org/download/")

    # 4. FFmpeg + NVENC / VideoToolbox
    ff = shutil.which("ffmpeg") or ("/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").is_file() else None)
    if ff:
        encs = subprocess.check_output([ff, "-hide_banner", "-encoders"], text=True, stderr=subprocess.DEVNULL)
        hw = "h264_nvenc" if "h264_nvenc" in encs else ("h264_videotoolbox" if "h264_videotoolbox" in encs else "libx264-only")
        check("FFmpeg + HW Encoder", True, f"{ff} ({hw})")
    else:
        check("FFmpeg + HW Encoder", False, "Install FFmpeg (Windows: winget install Gyan.FFmpeg)")

    # 5. Python packages
    for mod, hint in [
        ("PIL", "pip install Pillow"),
        ("edge_tts", "pip install edge-tts"),
        ("faster_whisper", "pip install faster-whisper (NVIDIA/CPU)"),
        ("soundfile", "pip install soundfile scipy numpy"),
        ("torch", "pip install torch --index-url https://download.pytorch.org/whl/cu124"),
    ]:
        try:
            m = __import__(mod)
            extra = ""
            if mod == "torch":
                extra = f" | cuda={m.cuda.is_available()}"
            check(f"Python: {mod}", True, f"v{getattr(m, '__version__', '?')}{extra}")
        except Exception:
            check(f"Python: {mod}", False, hint)

    # 6. Photoreal CC0 Manifest
    mf = STUDIO_ROOT / "Studio" / "Assets-Photoreal" / "manifest.json"
    check("CC0 Photoreal Assets", mf.is_file(), "Siap dipakai" if mf.is_file() else "Jalankan: python scripts/download_assets.py")


if __name__ == "__main__":
    main()
