#!/usr/bin/env python3
"""
Builds Editorial Serif Subtitles (.ass — matching @idlemerchantrng crisp Georgia Bold with black stroke,
ZERO ugly bulky UI boxes!) and muxes Blender 5.3.1 frames + Aura_Asep_master.wav into
Full-HD 1080x1920 24fps H.264 High-Profile VideoToolbox MP4.
"""
import json, shutil, subprocess, sys
from pathlib import Path

AURA_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video")
AUDIO_DIR = AURA_ROOT / "Assets" / "Audio"
SUB_DIR = AURA_ROOT / "Assets" / "Subtitles"
OUT_DIR = AURA_ROOT / "Output"
FRAMES_DIR = OUT_DIR / "frames"
SUB_DIR.mkdir(parents=True, exist_ok=True)
FF = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
FFP = shutil.which("ffprobe") or "/opt/homebrew/bin/ffprobe"


def fmt_ass_t(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def generate_serif_ass(tl_path: Path, ass_path: Path):
    tl = json.loads(tl_path.read_text())
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Georgia,66,&H00F8FAFC,&H000000FF,&H000B0B10,&H80000000,-1,0,0,0,100,100,0.5,0,1,5.5,3.5,2,70,70,380,1
Style: GoldCaps,Georgia,74,&H0058D8FF,&H000000FF,&H000B0B10,&H90000000,-1,0,0,0,100,100,1.5,0,1,6.5,4.0,2,60,60,375,1
Style: UjangItalic,Georgia,62,&H00F4F6FA,&H000000FF,&H000B0B10,&H80000000,-1,-1,0,0,100,100,0.5,0,1,5.0,3.0,2,70,70,380,1
Style: AsepCold,Georgia,68,&H00FFF6E0,&H000000FF,&H00080A12,&H90000000,-1,0,0,0,100,100,0.8,0,1,6.0,4.0,2,70,70,380,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev_lines = []
    for ln in tl.get("lines", []):
        s = fmt_ass_t(ln["start"] - 0.03)
        e = fmt_ass_t(ln["end"] + 0.14)
        spk = ln.get("speaker", "")
        txt = ln.get("sub", "").replace("\n", "\\N")
        if spk in ("pendekar", "raksasa") and ln.get("id") not in ("A07", "A16"):
            style = "GoldCaps"
            txt = txt.upper()
        elif spk == "ujang":
            style = "UjangItalic"
        elif spk == "asep":
            style = "AsepCold"
        else:
            style = "Default"
        ev_lines.append(f"Dialogue: 0,{s},{e},{style},,0,0,0,,{txt}")

    ass_path.write_text(header + "\n".join(ev_lines) + "\n", encoding="utf-8")
    print(f"[SUBTITLES] Wrote crisp Serif ASS: {ass_path} ({len(ev_lines)} events)")


def mux_final():
    tl_path = AUDIO_DIR / "timeline_aura.json"
    audio_path = AUDIO_DIR / "Aura_Asep_master.wav"
    ass_path = SUB_DIR / "Aura_Asep_Serif.ass"
    out_mp4 = OUT_DIR / "Aura-Video_Asep-Jangan-Bangunin_HD.mp4"

    generate_serif_ass(tl_path, ass_path)

    # Escape path for ffmpeg ass filter
    ass_esc = str(ass_path).replace("\\", "\\\\").replace(":", "\\:")
    cmd = [
        FF, "-y",
        "-framerate", "24",
        "-i", str(FRAMES_DIR / "f_%05d.png"),
        "-i", str(audio_path),
        "-vf", f"ass='{ass_esc}'",
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "h264_videotoolbox", "-profile:v", "high", "-q:v", "86", "-allow_sw", "0", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-map_metadata", "-1", "-shortest",
        str(out_mp4),
    ]
    print(f"[MUX] Encoding final Full-HD 1080x1920 24fps MP4 -> {out_mp4.name}")
    subprocess.run(cmd, check=True)
    probe = subprocess.run([FFP, "-v", "error", "-show_entries", "format=duration,size,bit_rate:stream=width,height,codec_name",
                            "-of", "json", str(out_mp4)], capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    dur = float(info["format"]["duration"]); mb = int(info["format"]["size"]) / 1048576.0
    print(f"[FINAL DONE] {out_mp4.name}: {dur:.2f}s, {mb:.2f} MiB")


if __name__ == "__main__":
    if "--ass-only" in sys.argv:
        generate_serif_ass(AUDIO_DIR / "timeline_aura.json", SUB_DIR / "Aura_Asep_Serif.ass")
    else:
        mux_final()
