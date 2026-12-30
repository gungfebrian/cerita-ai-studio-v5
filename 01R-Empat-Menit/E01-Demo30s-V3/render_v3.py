#!/usr/bin/env python3
"""
Guarded, zero-leak, SHA-256 cached 30fps Coastal Designer-Vinyl 3D Cinema Pipeline
for 01R · Empat Menit E01-Demo30s-V3.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

V3_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = V3_ROOT.parent
CERITA_ROOT = PROJECT_ROOT.parent
GUARD_SCRIPT = CERITA_ROOT.parent / "work" / "guard" / "render_guard.py"
ENGINE_DIR = V3_ROOT / "EngineV3"
BUILD_DIR = V3_ROOT / ".build"
BINARY = BUILD_DIR / "EmpatMenitV3"
OUTPUT_DIR = V3_ROOT / "Output"
KF_DIR = OUTPUT_DIR / "Preview-Keyframes"
MANIFEST = V3_ROOT / "manifest_v3.json"
GUARD_LOG = V3_ROOT / "guard_v3.jsonl"
AUDIO_DIR = V3_ROOT / "Audio"
MASTER_WAV = AUDIO_DIR / "E01_v3_master.wav"
TIMELINE_JSON = AUDIO_DIR / "timeline_v3.json"

SWIFT_FILES = [
    "V3Core.swift",
    "V3CharacterRig.swift",
    "V3WorldAndLighting.swift",
    "V3DirectorAndMain.swift",
]
ENV = os.environ.copy()
ENV["PATH"] = f"/opt/homebrew/bin:/usr/local/bin:{ENV.get('PATH', '')}"
PY_GUARD = "/opt/homebrew/bin/python3"


def sha256_files(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(p.name.encode())
        if p.is_file():
            h.update(p.read_bytes())
    return h.hexdigest()


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text()) if MANIFEST.is_file() else {}


def save_manifest(m: dict) -> None:
    MANIFEST.write_text(json.dumps(m, indent=2, sort_keys=True) + "\n")


def ensure_built(manifest: dict, force: bool = False) -> str:
    sources = [ENGINE_DIR / f for f in SWIFT_FILES]
    eh = sha256_files(sources)
    if not force and BINARY.is_file() and manifest.get("engine_hash") == eh:
        print(f"[CACHE HIT] EngineV3 binary up-to-date ({eh[:12]}).")
        return eh
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    cmd = [
        "swiftc", "-swift-version", "5", "-O",
        "-framework", "Metal", "-framework", "SceneKit", "-framework", "CoreGraphics",
        "-framework", "CoreText", "-framework", "AppKit", "-framework", "ImageIO",
        "-framework", "UniformTypeIdentifiers",
        *[str(p) for p in sources], "-o", str(BINARY),
    ]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        raise SystemExit(f"Swift compile failed (exit {r.returncode})")
    print(f"[BUILD OK] EmpatMenitV3 compiled in {time.monotonic() - t0:.2f}s")
    manifest["engine_hash"] = eh
    save_manifest(manifest)
    return eh


def run_keyframes(width: int) -> None:
    KF_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        PY_GUARD, str(GUARD_SCRIPT),
        "--timeout", "120", "--rss-mib", "2048", "--min-free-gib", "15",
        "--out-dir", str(KF_DIR), "--log", str(GUARD_LOG),
        "--", str(BINARY),
        "--v3-root", str(V3_ROOT),
        "--mode", "keyframes",
        "--width", str(width),
        "--out-dir", str(KF_DIR),
    ]
    subprocess.run(cmd, env=ENV, check=True)
    # Build 5x2 contact sheet for fast visual QC
    sheet = KF_DIR / "contact_sheet_v3.png"
    pngs = sorted(KF_DIR.glob("KF_*.png"))
    if pngs:
        ffmpeg = "/opt/homebrew/bin/ffmpeg"
        inputs = []
        for p in pngs:
            inputs += ["-i", str(p)]
        fc = f"concat=n={len(pngs)}:v=1:a=0,tile=5x2"
        subprocess.run(
            [ffmpeg, "-y", *inputs, "-filter_complex", fc, "-map_metadata", "-1", str(sheet)],
            env=ENV, capture_output=True, text=True, check=True,
        )
        print(f"[SHEET] Saved 10-frame QC contact sheet -> {sheet}")


def run_full(width: int, manifest: dict, eh: str, force: bool = False) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUTPUT_DIR / "E01-Empat-Menit-Demo30s-V3.mp4"
    ah = sha256_files([MASTER_WAV, TIMELINE_JSON])
    if not force and out_mp4.is_file() and manifest.get("render_hash") == f"{eh}:{ah}:{width}":
        print(f"[CACHE HIT] Final MP4 already up-to-date -> {out_mp4}")
        return

    w = max(180, min(1080, (width // 18) * 18))
    h = w * 16 // 9
    shell_pipe = (
        f'"{BINARY}" --v3-root "{V3_ROOT}" --mode stream --width {w} | '
        f'/opt/homebrew/bin/ffmpeg -y -f rawvideo -pix_fmt bgra -s {w}x{h} -r 30 -i - '
        f'-i "{MASTER_WAV}" '
        f'-map 0:v:0 -map 1:a:0 '
        f'-c:v h264_videotoolbox -profile:v high -q:v 72 -allow_sw 0 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -ar 48000 -ac 2 '
        f'-movflags +faststart -map_metadata -1 -shortest "{out_mp4}"'
    )
    cmd = [
        PY_GUARD, str(GUARD_SCRIPT),
        "--timeout", "360", "--rss-mib", "2048", "--min-free-gib", "15",
        "--out-dir", str(OUTPUT_DIR), "--log", str(GUARD_LOG),
        "--", "/bin/zsh", "-o", "pipefail", "-c", shell_pipe,
    ]
    subprocess.run(cmd, env=ENV, check=True)
    manifest["render_hash"] = f"{eh}:{ah}:{width}"
    save_manifest(manifest)
    sz = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] Final 30s Cinema V3 MP4 -> {out_mp4} ({sz:.2f} MiB)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["keyframes", "full"], default="keyframes")
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    manifest = load_manifest()
    eh = ensure_built(manifest, force=args.force)
    if args.mode == "keyframes":
        run_keyframes(args.width)
    else:
        run_full(args.width, manifest, eh, force=args.force)


if __name__ == "__main__":
    main()
