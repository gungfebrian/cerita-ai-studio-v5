#!/usr/bin/env python3
"""
Full-HD 1080×1920 4× Metal MSAA Guarded Trilogy Pipeline (01R · Empat Menit V5)
- Zero quality compromise: Full HD 1080x1920, 30 fps, 4x Metal MSAA, 4096 shadows,
  Hardware Metal SSAO, VideoToolbox High-Profile (-q:v 86 -allow_sw 0), AAC 48kHz 192k.
- Serialized 1 episode at a time under render_guard.py (>=15 GiB disk margin, safe RAM guard).
- Supports --mode keyframes (QC contact sheets first!) and --mode render (Full-HD MP4s).
"""
import argparse, json, shutil, subprocess, sys, time
from pathlib import Path

V5_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Trilogi-HD-V5")
ENGINE_DIR = V5_ROOT / "EngineV5"
BUILD_BIN = V5_ROOT / ".build" / "empat_menit_v5_hd"
AUDIO_DIR = V5_ROOT / "Audio"
OUT_DIR = V5_ROOT / "Output"
QC_DIR = OUT_DIR / "QC"
GUARD = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/work/guard/render_guard.py")
PY3 = "/opt/homebrew/bin/python3"
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFP = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"

EP_OUT_NAMES = {
    "E01": "01R-E01-Rekor-Empat-Menit-HD.mp4",
    "E02": "01R-E02-Struk-Kedua-Belas-HD.mp4",
    "E03": "01R-E03-Yang-Mulai-Duluan-HD.mp4",
}

def compile_engine():
    BUILD_BIN.parent.mkdir(parents=True, exist_ok=True)
    srcs = sorted(ENGINE_DIR.glob("*.swift"))
    need = not BUILD_BIN.is_file() or any(s.stat().st_mtime > BUILD_BIN.stat().st_mtime for s in srcs)
    if not need:
        print(f"[BUILD] Up-to-date: {BUILD_BIN.name}")
        return
    cmd = ["swiftc", "-O", *[str(s) for s in srcs], "-framework", "SceneKit", "-framework", "Metal",
           "-framework", "AppKit", "-framework", "CoreGraphics", "-framework", "CoreText",
           "-framework", "ImageIO", "-o", str(BUILD_BIN)]
    print("[BUILD] Compiling V5 Full-HD 4x MSAA Swift/Metal engine...")
    subprocess.run(cmd, check=True)
    print(f"[BUILD] Ready: {BUILD_BIN}")

def run_keyframes(episodes: list, width: int):
    QC_DIR.mkdir(parents=True, exist_ok=True)
    for ep in episodes:
        ep_dir = QC_DIR / ep
        if ep_dir.exists(): shutil.rmtree(ep_dir)
        ep_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(BUILD_BIN), "--v5-root", str(V5_ROOT), "--episode", ep, "--mode", "keyframes",
                        "--width", str(width), "--out-dir", str(ep_dir)], check=True)
        pngs = sorted(ep_dir.glob("KF_*.png"))
        sheet = QC_DIR / f"contact_sheet_{ep}_HD.png"
        cols = 5 if len(pngs) == 10 else 3
        rows = (len(pngs) + cols - 1) // cols
        inputs = []
        for p in pngs: inputs.extend(["-i", str(p)])
        fc = "".join(f"[{i}:v]scale=324:576[v{i}];" for i in range(len(pngs)))
        fc += "".join(f"[v{i}]" for i in range(len(pngs))) + f"xstack=inputs={len(pngs)}:layout="
        layouts = []
        for idx in range(len(pngs)):
            c, r = idx % cols, idx // cols
            layouts.append(f"{c*324}_{r*576}")
        fc += "|".join(layouts) + ":fill=black[out]"
        subprocess.run([FF, "-y", *inputs, "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", str(sheet)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[QC {ep}] Contact sheet ready: {sheet}")

def render_episode(ep: str, width: int):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    H = width * 16 // 9
    audio = AUDIO_DIR / f"{ep}_master.wav"
    out_mp4 = OUT_DIR / EP_OUT_NAMES[ep]
    pipe_cmd = (
        f'"{BUILD_BIN}" --v5-root "{V5_ROOT}" --episode {ep} --mode stream --width {width} '
        f'| "{FF}" -y -f rawvideo -pixel_format bgra -video_size {width}x{H} -framerate 30 -i - '
        f'-i "{audio}" -map 0:v:0 -map 1:a:0 '
        f'-c:v h264_videotoolbox -profile:v high -q:v 86 -allow_sw 0 -pix_fmt yuv420p '
        f'-c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart -map_metadata -1 -shortest "{out_mp4}"'
    )
    print(f"\n[RENDER {ep}] Full-HD {width}x{H} 4x MSAA -> {out_mp4.name}")
    gcmd = [PY3, str(GUARD), "--timeout", "360", "--rss-mib", "3072", "--min-free-gib", "15",
            "--out-dir", str(OUT_DIR), "--log", str(OUT_DIR / f"guard_{ep}_hd.jsonl"),
            "--", "/bin/zsh", "-c", f"set -o pipefail; {pipe_cmd}"]
    subprocess.run(gcmd, check=True)
    probe = subprocess.run([FFP, "-v", "error", "-show_entries", "format=duration,size,bit_rate:stream=width,height,codec_name",
                            "-of", "json", str(out_mp4)], capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    dur = float(info["format"]["duration"]); mb = int(info["format"]["size"]) / (1024*1024)
    print(f"[DONE {ep}] {out_mp4.name}: {width}x{H}, {dur:.2f}s, {mb:.2f} MiB")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["keyframes", "render"], required=True)
    ap.add_argument("--episodes", nargs="+", default=["E01", "E02", "E03"])
    ap.add_argument("--width", type=int, default=1080)
    args = ap.parse_args()
    compile_engine()
    if args.mode == "keyframes":
        run_keyframes(args.episodes, args.width)
    else:
        for i, ep in enumerate(args.episodes):
            render_episode(ep, args.width)
            if i + 1 < len(args.episodes):
                time.sleep(3.0) # short clean OS buffer release between episodes

if __name__ == "__main__":
    main()
