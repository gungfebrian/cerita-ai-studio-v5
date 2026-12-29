#!/usr/bin/env python3
"""
CERITA-AI · ZERO-SWIFT 1-PASS SUBTITLE OVERLAY + MP4 TRUE-PEAK GATE (WORKFLOW V5 · NVIDIA + MAC)
Berjalan seragam di Windows (NVIDIA NVENC), Linux (NVIDIA NVENC / libx264), dan macOS (VideoToolbox).

Keunggulan:
  1. Python Pillow merender HANYA strip PNG transparan kecil (< 3 MB total, < 1 detik) dengan
     Editorial Serif Bold (Georgia Bold di Windows/Mac, Liberation/DejaVu Serif di Linux),
     auto-fit `max_width = 900 px`, drop shadow, dan dukungan `word_timestamps.json` (Whisper)
     untuk *kinetic word-by-word gold highlight*.
  2. 1-Pass FFmpeg overlay + hardware encode (`h264_nvenc` / `h264_videotoolbox`) + limiter
     `alimiter=limit=0.835` + AAC 320k + `-map_metadata -1`.
  3. Built-In Post-Encode MP4 True-Peak Gate: langsung mengukur `ebur128=peak=true` pada FILE MP4
     FINAL agar lonjakan inter-sample AAC tidak pernah lolos!
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

STUDIO_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = STUDIO_ROOT / ".env"

FONT_CANDIDATES_BOLD = [
    # Windows
    r"C:\Windows\Fonts\georgiab.ttf",
    r"C:\Windows\Fonts\timesbd.ttf",
    # macOS
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/Library/Fonts/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
    # Linux
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
]
FONT_CANDIDATES_ITALIC = [
    r"C:\Windows\Fonts\georgiaz.ttf",
    r"C:\Windows\Fonts\georgiai.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf",
    "/Library/Fonts/Georgia Bold Italic.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",
]

STYLE_PRESETS: Dict[str, Dict[str, Any]] = {
    "hook_gold_bar": {"color": (255, 250, 240, 255), "highlight": (255, 214, 70, 255), "size": 52, "italic": False, "gold_bar": True},
    "narator":       {"color": (248, 248, 248, 255), "highlight": (255, 218, 90, 255), "size": 48, "italic": False, "gold_bar": False},
    "boss_gold":     {"color": (255, 215, 72, 255),  "highlight": (255, 255, 255, 255), "size": 50, "italic": False, "gold_bar": False},
    "dedi_italic":   {"color": (235, 246, 255, 255), "highlight": (125, 225, 255, 255), "size": 48, "italic": True,  "gold_bar": False},
    "alien_normal":  {"color": (210, 255, 228, 255), "highlight": (255, 232, 95, 255), "size": 48, "italic": False, "gold_bar": False},
    "asep_jomok":    {"color": (255, 244, 215, 255), "highlight": (255, 195, 65, 255), "size": 50, "italic": False, "gold_bar": False},
    "default":       {"color": (255, 255, 255, 255), "highlight": (255, 215, 70, 255), "size": 48, "italic": False, "gold_bar": False},
}


def load_studio_env() -> Dict[str, str]:
    cfg: Dict[str, str] = {}
    if ENV_FILE.is_file():
        for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            cfg[k.strip()] = v.strip().strip('"').strip("'")
    cfg.setdefault("VIDEO_ENCODER", "h264_videotoolbox" if platform.system() == "Darwin" else "h264_nvenc")
    cfg.setdefault("VIDEO_QUALITY_MAC", "76")
    cfg.setdefault("VIDEO_NVENC_PRESET", "p5")
    cfg.setdefault("VIDEO_NVENC_CQ", "18")
    return cfg


def find_ffmpeg() -> str:
    for cand in ("ffmpeg", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", r"C:\ffmpeg\bin\ffmpeg.exe"):
        hit = shutil.which(cand) or (cand if Path(cand).is_file() else None)
        if hit:
            return hit
    raise RuntimeError("ffmpeg tidak ditemukan!")


def ffmpeg_has_encoder(ffmpeg: str, enc: str) -> bool:
    try:
        out = subprocess.check_output([ffmpeg, "-hide_banner", "-encoders"], text=True, stderr=subprocess.DEVNULL)
        return enc in out
    except Exception:
        return False


def find_font(italic: bool = False) -> str:
    cands = FONT_CANDIDATES_ITALIC if italic else FONT_CANDIDATES_BOLD
    for p in cands + FONT_CANDIDATES_BOLD:
        if Path(p).is_file():
            return p
    raise FileNotFoundError("Font serif (Georgia Bold / Liberation Serif Bold) tidak ditemukan.")


def measure_mp4_loudness(ffmpeg: str, mp4_path: Path) -> Tuple[Optional[float], Optional[float]]:
    proc = subprocess.run(
        [ffmpeg, "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    stderr = proc.stderr
    m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", stderr)
    m_tp = re.findall(r"True peak:\s*\n\s*Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", stderr)
    lufs = float(m_i[-1]) if m_i else None
    tp = float(m_tp[-1]) if m_tp else None
    return lufs, tp


def render_subtitle_strip_png(
    out_png: Path,
    text: str,
    style_key: str,
    active_word_idx: Optional[int] = None,
    width: int = 1080,
    strip_height: int = 280,
    max_text_w: int = 900,
) -> None:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    st = STYLE_PRESETS.get(style_key, STYLE_PRESETS["default"])
    font_path = find_font(italic=bool(st["italic"]))
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if not lines:
        Image.new("RGBA", (width, strip_height), (0, 0, 0, 0)).save(out_png)
        return

    font_size = int(st["size"])
    probe_img = Image.new("RGBA", (16, 16))
    probe_draw = ImageDraw.Draw(probe_img)
    while font_size >= 28:
        font = ImageFont.truetype(font_path, font_size)
        widest = max(probe_draw.textbbox((0, 0), ln, font=font, stroke_width=3)[2] for ln in lines)
        if widest <= max_text_w:
            break
        font_size -= 2
    font = ImageFont.truetype(font_path, font_size)

    line_gap = int(font_size * 0.28)
    line_heights = [probe_draw.textbbox((0, 0), ln, font=font, stroke_width=3)[3] for ln in lines]
    total_h = sum(line_heights) + line_gap * (len(lines) - 1)
    y_cursor = (strip_height - total_h) // 2

    shadow_layer = Image.new("RGBA", (width, strip_height), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow_layer)
    text_layer = Image.new("RGBA", (width, strip_height), (0, 0, 0, 0))
    t_draw = ImageDraw.Draw(text_layer)

    if st.get("gold_bar"):
        bar_w = 130
        bar_y = max(12, y_cursor - 24)
        t_draw.rounded_rectangle(
            [(width - bar_w) // 2, bar_y, (width + bar_w) // 2, bar_y + 6],
            radius=3,
            fill=(255, 208, 66, 240),
        )

    global_word_i = 0
    for ln, lh in zip(lines, line_heights):
        words = ln.split(" ")
        line_w = probe_draw.textbbox((0, 0), ln, font=font, stroke_width=3)[2]
        x_cursor = (width - line_w) // 2
        space_w = probe_draw.textlength(" ", font=font)

        s_draw.text((x_cursor + 3, y_cursor + 5), ln, font=font, fill=(0, 0, 0, 195), stroke_width=4, stroke_fill=(0, 0, 0, 195))
        for wi, w in enumerate(words):
            fill_col = st["highlight"] if (active_word_idx is not None and global_word_i == active_word_idx) else st["color"]
            t_draw.text((x_cursor, y_cursor), w, font=font, fill=fill_col, stroke_width=3, stroke_fill=(0, 0, 0, 235))
            x_cursor += probe_draw.textlength(w, font=font) + (space_w if wi < len(words) - 1 else 0.0)
            global_word_i += 1
        y_cursor += lh + line_gap

    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=6))
    Image.alpha_composite(shadow_layer, text_layer).save(out_png, optimize=False)


def build_overlay_schedule(
    timeline: Dict[str, Any],
    words_data: Optional[Dict[str, Any]],
    tmp_dir: Path,
) -> List[Tuple[Path, float, float]]:
    words_by_id: Dict[str, List[Dict[str, Any]]] = {}
    if words_data:
        for wl in words_data.get("lines", []):
            if wl.get("words"):
                words_by_id[wl["id"]] = wl["words"]

    schedule: List[Tuple[Path, float, float]] = []
    idx = 0
    for ln in timeline.get("lines", []):
        sub = ln.get("sub", "").strip()
        if not sub:
            continue
        lid = ln["id"]
        st_key = ln.get("subtitle_style_key", "default")
        t_start = float(ln["start"])
        t_end = float(ln["end"])
        display_words = [w for w in sub.replace("\n", " ").split(" ") if w]
        w_ts = words_by_id.get(lid)

        if w_ts and len(w_ts) == len(display_words):
            for wi, wt in enumerate(w_ts):
                ws = max(t_start, float(wt["start"]))
                we = float(w_ts[wi + 1]["start"]) if wi + 1 < len(w_ts) else t_end
                we = max(ws + 0.04, min(t_end, we))
                png = tmp_dir / f"sub_{idx:04d}.png"
                render_subtitle_strip_png(png, sub, st_key, active_word_idx=wi)
                schedule.append((png, ws, we))
                idx += 1
        else:
            png = tmp_dir / f"sub_{idx:04d}.png"
            render_subtitle_strip_png(png, sub, st_key, active_word_idx=None)
            schedule.append((png, t_start, t_end))
            idx += 1
    return schedule


def fix_audio_only(ffmpeg: str, video_in: Path, audio_in: Optional[Path], out_mp4: Path, max_tp_dbtp: float) -> None:
    aac_codec = "aac_at" if (platform.system() == "Darwin" and ffmpeg_has_encoder(ffmpeg, "aac_at")) else "aac"
    af = "alimiter=limit=0.835:attack=1:release=40:level=disabled"
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_in)]
    if audio_in is not None:
        cmd += ["-i", str(audio_in), "-map", "0:v:0", "-map", "1:a:0"]
    else:
        cmd += ["-map", "0:v:0", "-map", "0:a:0"]
    cmd += [
        "-c:v", "copy", "-af", af,
        "-c:a", aac_codec, "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-map_metadata", "-1", str(out_mp4),
    ]
    subprocess.check_call(cmd)
    lufs, tp = measure_mp4_loudness(ffmpeg, out_mp4)
    print(f"[MP4 AUDIO GATE] Integrated={lufs} LUFS | TruePeak={tp} dBTP (limit <= {max_tp_dbtp} dBTP)", flush=True)
    if tp is not None and tp > max_tp_dbtp:
        raise RuntimeError(f"FAIL MP4 True-Peak Gate: {tp} dBTP > {max_tp_dbtp} dBTP!")


def mux_1pass(
    ffmpeg: str,
    video_in: Path,
    audio_in: Path,
    timeline_path: Path,
    out_mp4: Path,
    words_path: Optional[Path],
    y_pos: int,
    max_tp_dbtp: float,
) -> None:
    cfg = load_studio_env()
    timeline = json.loads(timeline_path.read_text(encoding="utf-8"))
    words_data = json.loads(words_path.read_text(encoding="utf-8")) if (words_path and words_path.is_file()) else None

    tmp_dir = Path(tempfile.mkdtemp(prefix="cerita_sub_strips_"))
    try:
        schedule = build_overlay_schedule(timeline, words_data, tmp_dir)
        print(f"[SUBTITLES] Rendered {len(schedule)} transparent PNG strips", flush=True)

        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_in), "-i", str(audio_in)]
        for png, _, _ in schedule:
            cmd += ["-i", str(png)]

        if schedule:
            fc_parts = []
            prev = "[0:v]"
            for i, (_, ts, te) in enumerate(schedule):
                inp_idx = i + 2
                nxt = "[vout]" if i == len(schedule) - 1 else f"[v{i}]"
                fc_parts.append(f"{prev}[{inp_idx}:v]overlay=0:{y_pos}:enable='between(t,{ts:.3f},{te:.3f})'{nxt}")
                prev = nxt
            cmd += ["-filter_complex", ";".join(fc_parts), "-map", "[vout]", "-map", "1:a:0"]
        else:
            cmd += ["-map", "0:v:0", "-map", "1:a:0"]

        enc = cfg["VIDEO_ENCODER"].strip()
        if enc == "h264_nvenc" and ffmpeg_has_encoder(ffmpeg, "h264_nvenc"):
            cmd += [
                "-c:v", "h264_nvenc",
                "-preset", cfg.get("VIDEO_NVENC_PRESET", "p5"),
                "-rc", "vbr", "-cq", str(cfg.get("VIDEO_NVENC_CQ", "18")), "-b:v", "0",
                "-profile:v", "high", "-pix_fmt", "yuv420p",
            ]
        elif enc == "h264_videotoolbox" and platform.system() == "Darwin":
            cmd += ["-c:v", "h264_videotoolbox", "-profile:v", "high", "-q:v", str(cfg.get("VIDEO_QUALITY_MAC", "76")), "-allow_sw", "0", "-pix_fmt", "yuv420p"]
        else:
            cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p"]

        aac_codec = "aac_at" if (platform.system() == "Darwin" and ffmpeg_has_encoder(ffmpeg, "aac_at")) else "aac"
        cmd += [
            "-af", "alimiter=limit=0.835:attack=1:release=40:level=disabled",
            "-c:a", aac_codec, "-b:a", "320k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart", "-map_metadata", "-1", str(out_mp4),
        ]
        print(f"[MUX 1-PASS] Encoding final MP4 (video={enc}, audio={aac_codec})...", flush=True)
        subprocess.check_call(cmd)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    lufs, tp = measure_mp4_loudness(ffmpeg, out_mp4)
    print(f"[MP4 AUDIO GATE] Integrated={lufs} LUFS | TruePeak={tp} dBTP (limit <= {max_tp_dbtp} dBTP)", flush=True)
    if tp is not None and tp > max_tp_dbtp:
        raise RuntimeError(f"FAIL MP4 True-Peak Gate: {tp} dBTP > {max_tp_dbtp} dBTP!")


def main() -> None:
    ap = argparse.ArgumentParser(description="Cerita-AI Zero-Swift 1-Pass Subtitle Overlay & MP4 True-Peak Masterer (V5 · NVIDIA + Mac)")
    ap.add_argument("--video", required=True, help="Input MP4 visual")
    ap.add_argument("--audio", default=None, help="Input master WAV 48kHz")
    ap.add_argument("--timeline", default=None, help="Path timeline_*.json")
    ap.add_argument("--words", default=None, help="Opsional: word_timestamps.json dari whisper_qc_and_words.py")
    ap.add_argument("--out", required=True, help="Output MP4 final")
    ap.add_argument("--y-pos", type=int, default=1340, help="Posisi Y zona aman subtitel 9:16 (default: 1340)")
    ap.add_argument("--max-tp", type=float, default=-1.5, help="Batas maksimal True Peak MP4 final dalam dBTP (default: -1.5)")
    ap.add_argument("--fix-audio-only", action="store_true", help="Mode cepat 2 detik: hanya perbaiki True Peak audio MP4 (tanpa re-encode video)")
    args = ap.parse_args()

    ffmpeg = find_ffmpeg()
    out_mp4 = Path(args.out).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if args.fix_audio_only:
        fix_audio_only(ffmpeg, Path(args.video).resolve(), Path(args.audio).resolve() if args.audio else None, out_mp4, args.max_tp)
    else:
        if not args.audio or not args.timeline:
            ap.error("--audio dan --timeline wajib diisi kecuali memakai --fix-audio-only")
        mux_1pass(ffmpeg, Path(args.video).resolve(), Path(args.audio).resolve(), Path(args.timeline).resolve(), out_mp4, Path(args.words).resolve() if args.words else None, args.y_pos, args.max_tp)


if __name__ == "__main__":
    main()
