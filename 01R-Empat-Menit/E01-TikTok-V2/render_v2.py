#!/usr/bin/env python3
"""
Guarded, zero-leak, SHA-256 cached 30fps Soft-Block Vinyl Toon 3D Pipeline
for 01R · Empat Menit E01-TikTok-V2 ("Rekor 4 Menit").
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

V2_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = V2_ROOT.parent
CERITA_ROOT = PROJECT_ROOT.parent
GUARD_SCRIPT = CERITA_ROOT.parent / "work" / "guard" / "render_guard.py"
ENGINE_DIR = V2_ROOT / "EngineV2"
BUILD_DIR = V2_ROOT / ".build"
BINARY = BUILD_DIR / "EmpatMenitV2"
OUTPUT_DIR = V2_ROOT / "Output"
KF_DIR = OUTPUT_DIR / "Preview-Keyframes"
MANIFEST = V2_ROOT / "manifest_v2.json"
GUARD_LOG = V2_ROOT / "guard_v2.jsonl"
VISUAL_DIR = PROJECT_ROOT / "Visual"
AUDIO_DIR = V2_ROOT / "Audio"
MASTER_WAV = AUDIO_DIR / "E01_v2_master.wav"
TIMELINE_JSON = AUDIO_DIR / "timeline_v2.json"

SWIFT_FILES = ["V2Core.swift", "V2FacesAndFX.swift", "V2WorldAndRig.swift", "V2Main.swift"]
ENV = os.environ.copy()
ENV["PATH"] = f"/opt/homebrew/bin:/usr/local/bin:{ENV.get('PATH', '')}"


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
        print(f"[CACHE HIT] EngineV2 binary up-to-date ({eh[:12]}).")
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
    print(f"[BUILD OK] EmpatMenitV2 compiled in {time.monotonic() - t0:.2f}s")
    manifest["engine_hash"] = eh
    save_manifest(manifest)
    return eh


def run_keyframes(width: int) -> None:
    KF_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        "python3", str(GUARD_SCRIPT),
        "--out-dir", str(KF_DIR), "--log", str(GUARD_LOG),
        "--rss-mib", "2048", "--min-free-gib", "15", "--timeout", "120", "--interval", "0.25", "--",
        str(BINARY), "--v2-root", str(V2_ROOT), "--visual-dir", str(VISUAL_DIR),
        "--mode", "keyframes", "--width", str(width), "--out-dir", str(KF_DIR),
    ]
    r = subprocess.run(cmd, env=ENV)
    if r.returncode != 0:
        raise SystemExit(f"Keyframes failed ({r.returncode})")
    pngs = sorted(KF_DIR.glob("KF_*.png"))
    if len(pngs) == 12:
        sheet = KF_DIR / "Contact-E01-TikTok-V2.jpg"
        inp = []
        for p in pngs:
            inp += ["-i", str(p)]
        fc = (
            "[0:v][1:v][2:v][3:v]hstack=inputs=4[r1];"
            "[4:v][5:v][6:v][7:v]hstack=inputs=4[r2];"
            "[8:v][9:v][10:v][11:v]hstack=inputs=4[r3];"
            "[r1][r2][r3]vstack=inputs=3,scale=1440:-2[out]"
        )
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inp,
             "-filter_complex", fc, "-map", "[out]", "-q:v", "3", str(sheet)],
            env=ENV, check=True, timeout=30,
        )
        print(f"[CONTACT SHEET] {sheet}")


def run_final(engine_hash: str, width: int, manifest: dict, force: bool) -> None:
    tl = json.loads(TIMELINE_JSON.read_text())
    fps = int(tl["fps"])
    expected_frames = int(tl["total_frames"])
    h = width * 16 // 9
    out_mp4 = OUTPUT_DIR / "E01-Rekor-4-Menit-TikTok-V2.mp4"
    in_hash = sha256_files([TIMELINE_JSON, MASTER_WAV, AUDIO_DIR / "E01_v2_lipsync_30fps.csv"]) + f"|{engine_hash}|{width}"
    if not force and out_mp4.is_file() and manifest.get("final_hash") == in_hash:
        print(f"[CACHE HIT] {out_mp4.name} up-to-date.")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[RENDER] {out_mp4.name} ({width}x{h} @ {fps}fps, {expected_frames} frames + mastered audio) under render_guard.py ...")
    with tempfile.TemporaryDirectory(prefix=".v2-", dir=V2_ROOT) as tmpdir:
        tmp_mp4 = Path(tmpdir) / out_mp4.name
        tel_log = Path(tmpdir) / "tel.log"
        pipe = (
            f"set -euo pipefail; "
            f"\"{BINARY}\" --v2-root \"{V2_ROOT}\" --visual-dir \"{VISUAL_DIR}\" --mode stream --width {width} 2>\"{tel_log}\" "
            f"| ffmpeg -hide_banner -loglevel error -y "
            f"-f rawvideo -pixel_format bgra -s {width}x{h} -framerate {fps} -threads 1 -i pipe:0 "
            f"-i \"{MASTER_WAV}\" -map 0:v:0 -map 1:a:0 "
            f"-c:v libx264 -threads 2 -preset fast -x264-params rc-lookahead=8 -crf 17 "
            f"-vf \"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p\" "
            f"-color_primaries bt709 -color_trc bt709 -colorspace bt709 "
            f"-c:a aac -b:a 192k -ar 48000 -ac 2 -shortest -map_metadata -1 -movflags +faststart "
            f"\"{tmp_mp4}\""
        )
        cmd = [
            "python3", str(GUARD_SCRIPT),
            "--out-dir", str(OUTPUT_DIR), "--log", str(GUARD_LOG),
            "--rss-mib", "2048", "--min-free-gib", "15", "--timeout", "300", "--interval", "0.5", "--grace", "2",
            "--", "/bin/zsh", "-c", pipe,
        ]
        r = subprocess.run(cmd, env=ENV, capture_output=True, text=True)
        tel_text = tel_log.read_text(errors="replace") if tel_log.is_file() else ""
        if r.returncode != 0:
            print(tel_text, file=sys.stderr)
            print(r.stderr, file=sys.stderr)
            raise SystemExit(f"Render failed ({r.returncode})")
        guard_json = {}
        for ln in reversed(r.stderr.splitlines()):
            if ln.startswith("{"):
                guard_json = json.loads(ln)
                break
        probe = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-count_frames",
            "-show_entries", "stream=codec_type,codec_name,width,height,nb_read_frames,sample_rate,channels:format=duration,size",
            "-of", "json", str(tmp_mp4),
        ], env=ENV, text=True))
        os.replace(tmp_mp4, out_mp4)
        audit = {
            "file": out_mp4.name,
            "engine_hash": engine_hash,
            "guard": guard_json,
            "telemetry": tel_text.strip().splitlines()[-1] if tel_text.strip() else "",
            "ffprobe": probe,
        }
        (OUTPUT_DIR / "audit_v2.json").write_text(json.dumps(audit, indent=2) + "\n")
        manifest["final_hash"] = in_hash
        save_manifest(manifest)
        print(f"[OK] {out_mp4} ({round(out_mp4.stat().st_size/1048576, 2)} MiB), group_peak_rss={guard_json.get('group_peak_mib')} MiB, elapsed={guard_json.get('elapsed_s')}s")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["keyframes", "final"], default="final")
    p.add_argument("--width", type=int, default=720)
    p.add_argument("--force", action="store_true")
    args = p.parse_args()
    m = load_manifest()
    eh = ensure_built(m, force=args.force)
    if args.mode == "keyframes":
        run_keyframes(args.width)
    else:
        run_final(eh, args.width, m, force=args.force)


if __name__ == "__main__":
    main()
