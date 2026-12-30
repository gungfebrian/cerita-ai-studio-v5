#!/usr/bin/env python3
"""
4-Artstyle / 4-Shader / 4-Animation Full-HD 1080x1920 4x Metal MSAA Lab
Produces:
- StyleA_Pixar-SSS-Cinema_HD.mp4
- StyleB_SpiderVerse-CelToon_HD.mp4
- StyleC_StopMotion-FeltClay_HD.mp4
- StyleD_Editorial-NeonRim_HD.mp4
- StyleLab_4-Way-Comparison_HD.mp4 (2x2 live side-by-side comparison!)
"""
import argparse, shutil, subprocess, time
from pathlib import Path

ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/StyleLab-HD")
ENG = ROOT / "Engine"
BIN = ROOT / ".build" / "stylelab_hd"
OUT = ROOT / "Output"
QC = OUT / "QC"
SRC_AUDIO = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Trilogi-HD-V5/Audio/E01_master.wav")
DEMO_AUDIO = ROOT / "demo_audio_10s.wav"
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"

STYLES = [
    ("StyleA", "StyleA_Pixar-SSS-Cinema_HD.mp4"),
    ("StyleB", "StyleB_SpiderVerse-CelToon_HD.mp4"),
    ("StyleC", "StyleC_StopMotion-FeltClay_HD.mp4"),
    ("StyleD", "StyleD_Editorial-NeonRim_HD.mp4"),
]

def build():
    BIN.parent.mkdir(parents=True, exist_ok=True)
    srcs = sorted(ENG.glob("*.swift"))
    if not BIN.is_file() or any(s.stat().st_mtime > BIN.stat().st_mtime for s in srcs):
        print("[BUILD] Compiling StyleLab-HD (4 custom Metal shaders)...")
        subprocess.run(["swiftc", "-O", *[str(s) for s in srcs], "-framework", "SceneKit", "-framework", "Metal",
                        "-framework", "AppKit", "-framework", "CoreGraphics", "-framework", "CoreText",
                        "-framework", "ImageIO", "-o", str(BIN)], check=True)
        print("[BUILD] Ready:", BIN)

def prep_audio():
    if not DEMO_AUDIO.is_file():
        # Extract 10.5s warm banter clip from E01_master.wav (12.6s -> 23.1s: Sari pen ritual + Bima "Rekornya nggak pernah lewat empat menit, kan?")
        subprocess.run([FF, "-y", "-ss", "12.6", "-t", "10.5", "-i", str(SRC_AUDIO),
                        "-af", "afade=t=in:st=0:d=0.25,afade=t=out:st=10.1:d=0.4",
                        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(DEMO_AUDIO)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def run_keyframes():
    QC.mkdir(parents=True, exist_ok=True)
    for sid, _ in STYLES:
        subprocess.run([str(BIN), "--style", sid, "--mode", "keyframes", "--width", "1080", "--out-dir", str(QC)], check=True)
    # Build 4x2 side-by-side contact sheet (Top row: Wide A B C D | Bottom row: CloseUp A B C D)
    order = [QC / f"KF_{sid}_Wide.png" for sid, _ in STYLES] + [QC / f"KF_{sid}_CloseUp.png" for sid, _ in STYLES]
    sheet = QC / "StyleLab_4Styles_ContactSheet.png"
    inputs = []
    for p in order: inputs.extend(["-i", str(p)])
    fc = "".join(f"[{i}:v]scale=360:640[v{i}];" for i in range(8))
    fc += "".join(f"[v{i}]" for i in range(8))
    fc += "xstack=inputs=8:layout=0_0|360_0|720_0|1080_0|0_640|360_640|720_640|1080_640:fill=black[out]"
    subprocess.run([FF, "-y", *inputs, "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", str(sheet)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[QC] 4-Style Contact Sheet ready: {sheet}")

def run_render():
    OUT.mkdir(parents=True, exist_ok=True)
    prep_audio()
    mp4s = []
    for sid, fname in STYLES:
        out_mp4 = OUT / fname
        mp4s.append(out_mp4)
        cmd = (
            f'"{BIN}" --style {sid} --mode stream --width 1080 '
            f'| "{FF}" -y -f rawvideo -pixel_format bgra -video_size 1080x1920 -framerate 30 -i - '
            f'-i "{DEMO_AUDIO}" -map 0:v:0 -map 1:a:0 '
            f'-c:v h264_videotoolbox -profile:v high -q:v 86 -allow_sw 0 -pix_fmt yuv420p '
            f'-c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart -map_metadata -1 -shortest "{out_mp4}"'
        )
        print(f"[RENDER] {fname} (1080x1920 4x MSAA)...")
        subprocess.run(["/bin/zsh", "-c", f"set -o pipefail; {cmd}"], check=True)
        print(f"  [OK] {fname} ({out_mp4.stat().st_size/1048576:.2f} MiB)")
        time.sleep(1.5)

    # Also build 2x2 Side-by-Side Comparison Grid MP4 (1080x1920 vertical!)
    grid_mp4 = OUT / "StyleLab_4-Way-Comparison_HD.mp4"
    fc = ("[0:v]scale=540:960[a];[1:v]scale=540:960[b];[2:v]scale=540:960[c];[3:v]scale=540:960[d];"
          "[a][b][c][d]xstack=inputs=4:layout=0_0|540_0|0_960|540_960[v]")
    subprocess.run([FF, "-y", "-i", str(mp4s[0]), "-i", str(mp4s[1]), "-i", str(mp4s[2]), "-i", str(mp4s[3]),
                    "-filter_complex", fc, "-map", "[v]", "-map", "0:a:0",
                    "-c:v", "h264_videotoolbox", "-profile:v", "high", "-q:v", "86", "-allow_sw", "0", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart", "-map_metadata", "-1", str(grid_mp4)], check=True)
    print(f"[DONE] 4-Way Grid: {grid_mp4.name} ({grid_mp4.stat().st_size/1048576:.2f} MiB)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["keyframes", "render"], required=True)
    args = ap.parse_args()
    build()
    if args.mode == "keyframes": run_keyframes()
    else: run_render()
