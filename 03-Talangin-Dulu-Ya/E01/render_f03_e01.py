#!/usr/bin/env python3
"""
Hardware-Safe Apple M5 VideoToolbox 3D Pipeline for Film 03 · Talangin Dulu Ya (E01).
Produces BOTH RAW and BLEEP-FYP MP4 variants (~160 MiB peak RAM, zero PNG dumps!).
"""
import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

EP_ROOT = Path(__file__).resolve().parent
CERITA_ROOT = EP_ROOT.parent.parent
GUARD_SCRIPT = CERITA_ROOT.parent / "work" / "guard" / "render_guard.py"
ENGINE_DIR = EP_ROOT / "EngineF03"
BUILD_DIR = EP_ROOT / ".build"
BINARY = BUILD_DIR / "TalanginDuluYaF03"
OUTPUT_DIR = EP_ROOT / "Output"
KF_DIR = OUTPUT_DIR / "Preview-Keyframes"
AUDIO_DIR = EP_ROOT / "Audio"
MANIFEST = EP_ROOT / "manifest_f03_e01.json"
GUARD_LOG = EP_ROOT / "guard_f03_e01.jsonl"

SWIFT_FILES = ["F03Core.swift", "F03Characters.swift", "F03CafeWorld.swift", "F03DirectorMain.swift"]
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


def ensure_built(manifest: dict, force: bool = False) -> str:
    srcs = [ENGINE_DIR / f for f in SWIFT_FILES]
    eh = sha256_files(srcs)
    if not force and BINARY.is_file() and manifest.get("engine_hash") == eh:
        print(f"[CACHE HIT] EngineF03 binary up-to-date ({eh[:12]}).")
        return eh
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    cmd = [
        "swiftc", "-swift-version", "5", "-O",
        "-framework", "Metal", "-framework", "SceneKit", "-framework", "CoreGraphics",
        "-framework", "CoreText", "-framework", "AppKit", "-framework", "ImageIO",
        "-framework", "UniformTypeIdentifiers",
        *[str(p) for p in srcs], "-o", str(BINARY),
    ]
    r = subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit(f"Swift compile failed:\n{r.stderr}")
    print(f"[BUILD OK] TalanginDuluYaF03 compiled in {time.monotonic() - t0:.2f}s")
    manifest["engine_hash"] = eh
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    return eh


def run_keyframes(width: int) -> None:
    KF_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        PY_GUARD, str(GUARD_SCRIPT), "--timeout", "120", "--rss-mib", "2048", "--min-free-gib", "15",
        "--out-dir", str(KF_DIR), "--log", str(GUARD_LOG), "--",
        str(BINARY), "--ep-root", str(EP_ROOT), "--mode", "keyframes", "--variant", "bleep", "--width", str(width), "--out-dir", str(KF_DIR)
    ], env=ENV, check=True)
    pngs = sorted(KF_DIR.glob("KF_*.png"))
    sheet = KF_DIR / "contact_sheet_f03_e01.png"
    inputs = [x for p in pngs for x in ("-i", str(p))]
    subprocess.run(["/opt/homebrew/bin/ffmpeg", "-y", *inputs, "-filter_complex", f"concat=n={len(pngs)}:v=1:a=0,tile=5x2", "-map_metadata", "-1", str(sheet)], env=ENV, capture_output=True, check=True)
    # Auto-cleanup individual KF PNGs (keep contact sheet only!)
    for p in pngs:
        p.unlink(missing_ok=True)
    print(f"[SHEET] Saved 10-frame QC sheet -> {sheet}")


def render_variant(variant: str, width: int) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    w = max(180, min(1080, (width // 18) * 18))
    h = w * 16 // 9
    wav = AUDIO_DIR / ("F03_E01_master_BLEEP.wav" if variant == "bleep" else "F03_E01_master_RAW.wav")
    out_mp4 = OUTPUT_DIR / ("F03-E01-Talangin-Dulu-Ya-BLEEP-FYP.mp4" if variant == "bleep" else "F03-E01-Talangin-Dulu-Ya-RAW.mp4")
    pipe = (
        f'"{BINARY}" --ep-root "{EP_ROOT}" --mode stream --variant {variant} --width {w} | '
        f'/opt/homebrew/bin/ffmpeg -y -f rawvideo -pix_fmt bgra -s {w}x{h} -r 30 -i - '
        f'-i "{wav}" -map 0:v:0 -map 1:a:0 '
        f'-c:v h264_videotoolbox -profile:v high -q:v 72 -allow_sw 0 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart -map_metadata -1 -shortest "{out_mp4}"'
    )
    subprocess.run([
        PY_GUARD, str(GUARD_SCRIPT), "--timeout", "300", "--rss-mib", "2048", "--min-free-gib", "15",
        "--out-dir", str(OUTPUT_DIR), "--log", str(GUARD_LOG), "--",
        "/bin/zsh", "-o", "pipefail", "-c", pipe
    ], env=ENV, check=True)
    print(f"[DONE] {out_mp4.name} ({out_mp4.stat().st_size / 1048576:.2f} MiB)")
    return out_mp4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["keyframes", "both"], default="both")
    ap.add_argument("--width", type=int, default=720)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.is_file() else {}
    ensure_built(manifest, force=args.force)
    if args.mode == "keyframes":
        run_keyframes(args.width)
    else:
        run_keyframes(360)
        render_variant("raw", args.width)
        time.sleep(2.5)  # Hardware thermal cool-down breather between renders!
        render_variant("bleep", args.width)


if __name__ == "__main__":
    main()
