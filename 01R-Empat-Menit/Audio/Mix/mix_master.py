#!/usr/bin/env python3
"""
mix_master.py — Reusable Cinema & TikTok Microdrama Mastering Pipeline for 01R-Empat-Menit
Combines Voice + SFX + Music stems into mono-compatible 48 kHz stereo masters:
  - Center-locked crystal-clear dialogue
  - Smooth sidechain-ducked romantic underscore (-18 to -22 dB under speech, 40ms attack / 380ms release)
  - Balanced tactile foley & coastal/bus ambience
  - Two-pass linear EBU R128 loudnorm targeting -15.0 LUFS integrated, <= -1.0 dBTP true peak
  - Exact durations (E01 54.000s, E02 56.000s, E03 66.000s), -map_metadata -1, zero stray temp files.
"""

import argparse
import json
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

FFMPEG = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"

EPISODES = {
    "E01": 54.000,
    "E02": 56.000,
    "E03": 66.000,
}

TARGET_I = -15.0
TARGET_TP = -1.0
TARGET_LRA = 9.0


def run_cmd(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}")
    return proc


def build_filtergraph(duration_sec: float) -> str:
    """
    Input 0: Voice dialogue
    Input 1: SFX & ambience
    Input 2: Music underscore
    """
    return (
        # Voice: center-locked mono-compatible stereo, phone-speaker clarity polish, split to mix + sidechain key
        "[0:a]aresample=48000,"
        "pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1,"
        "highpass=f=85,"
        "equalizer=f=2600:t=q:w=1.1:g=1.4,"
        "acompressor=threshold=-22dB:ratio=2.4:attack=8:release=110:makeup=1.5dB,"
        "asplit=2[v_mix][v_sc];"
        # Music: warm silk tone, pre-balanced -11.5 dB, sidechain-ducked ~18-22 dB under Voice (40ms atk / 380ms rel)
        "[2:a]aresample=48000,"
        "highpass=f=60,lowpass=f=12000,"
        "volume=-11.5dB[m_pre];"
        "[m_pre][v_sc]sidechaincompress="
        "threshold=0.014:ratio=10:attack=40:release=380:knee=4:makeup=1:detection=rms:link=average[m_duck];"
        # SFX: clean phone-safe sub filter, balanced -3.5 dB relative to dialogue peaks
        "[1:a]aresample=48000,"
        "highpass=f=48,"
        "volume=-3.5dB[s_bal];"
        # Sum all 3 stems cleanly (normalize=0 preserves calibrated headroom!), pad/trim exact duration
        f"[v_mix][s_bal][m_duck]amix=inputs=3:duration=longest:dropout_transition=0:normalize=0,"
        f"apad=whole_dur={duration_sec:.3f},atrim=0:{duration_sec:.3f},asetpts=PTS-STARTPTS[mix]"
    )


def parse_loudnorm_json(stderr_text: str) -> dict:
    # Extract the JSON block printed by loudnorm=print_format=json
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr_text, re.DOTALL)
    if not matches:
        raise RuntimeError(f"Could not parse loudnorm JSON from ffmpeg stderr:\n{stderr_text[-1200:]}")
    return json.loads(matches[-1])


def verify_master(path: Path) -> dict:
    # 1. ffprobe stream info
    probe = run_cmd([
        FFPROBE, "-v", "error", "-show_entries",
        "stream=codec_name,sample_rate,channels,duration",
        "-of", "json", str(path)
    ])
    stream = json.loads(probe.stdout)["streams"][0]

    # 2. ebur128 integrated loudness & true peak
    eb = run_cmd([
        FFMPEG, "-hide_banner", "-i", str(path),
        "-af", "ebur128=peak=true", "-f", "null", "-"
    ])
    lufs = lra = tp = None
    in_summary = False
    for line in eb.stderr.splitlines():
        if "Summary:" in line:
            in_summary = True
        if in_summary:
            s = line.strip()
            if s.startswith("I:") and "LUFS" in s:
                lufs = float(s.split()[1])
            elif s.startswith("LRA:") and "LU" in s:
                lra = float(s.split()[1])
            elif s.startswith("Peak:") and "dBFS" in s:
                tp = float(s.split()[1])

    # 3. Mono fold-down compatibility check
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    samples = struct.unpack(f"<{len(raw)//2}h", raw)
    st_sq = sum((s / 32768.0) ** 2 for s in samples) / len(samples)
    mo_sq = sum(((0.5 * (samples[i] + samples[i + 1])) / 32768.0) ** 2 for i in range(0, len(samples), 2)) / (len(samples) // 2)
    mono_delta_db = 10.0 * math.log10(mo_sq / st_sq) if (st_sq > 0 and mo_sq > 0) else 0.0

    return {
        "codec": stream["codec_name"],
        "sample_rate": int(stream["sample_rate"]),
        "channels": int(stream["channels"]),
        "duration": float(stream["duration"]),
        "lufs": lufs,
        "lra": lra,
        "true_peak_dbtp": tp,
        "mono_fold_db": round(mono_delta_db, 2),
    }


def mix_episode(audio_root: Path, ep: str, dur: float) -> dict:
    voice_wav = audio_root / "Voice" / f"{ep}_dialogue.wav"
    sfx_wav = audio_root / "SFX" / f"{ep}_sfx.wav"
    music_wav = audio_root / "Music" / f"{ep}_music.wav"
    out_wav = audio_root / "Mix" / f"{ep}_master.wav"

    for p in (voice_wav, sfx_wav, music_wav):
        if not p.is_file():
            raise FileNotFoundError(f"Missing stem for {ep}: {p}")

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    fg = build_filtergraph(dur)

    with tempfile.TemporaryDirectory(prefix=f"mix_{ep}_") as tmpdir:
        pre_wav = Path(tmpdir) / f"{ep}_premix.wav"

        # Step 1: Render float32 premix (preserves full headroom for exact 2-pass loudnorm)
        run_cmd([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(voice_wav), "-i", str(sfx_wav), "-i", str(music_wav),
            "-filter_complex", fg,
            "-map", "[mix]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le",
            str(pre_wav)
        ])

        # Step 2: Loudnorm Pass 1 (measure exact EBU R128 parameters)
        pass1 = run_cmd([
            FFMPEG, "-hide_banner", "-i", str(pre_wav),
            "-af", f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json",
            "-f", "null", "-"
        ])
        m = parse_loudnorm_json(pass1.stderr)

        # Step 3: Loudnorm Pass 2 (linear=true preserves all dead-silence & micro-dynamics!)
        ln_filter = (
            f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:"
            f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
            f"offset={m['target_offset']}:linear=true:print_format=summary,"
            f"aresample=48000,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}"
        )
        run_cmd([
            FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(pre_wav),
            "-af", ln_filter,
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
            "-map_metadata", "-1",
            str(out_wav)
        ])

    stats = verify_master(out_wav)
    stats["path"] = str(out_wav)
    return stats


def main():
    parser = argparse.ArgumentParser(description="Master E01/E02/E03 audio mixes for 01R-Empat-Menit")
    parser.add_argument(
        "--audio-root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Path to 01R-Empat-Menit/Audio directory",
    )
    parser.add_argument(
        "--episodes",
        nargs="+",
        default=["E01", "E02", "E03"],
        choices=list(EPISODES.keys()),
        help="Episodes to master",
    )
    args = parser.parse_args()
    audio_root = Path(args.audio_root)

    print(f"Mastering episodes {args.episodes} from {audio_root} ...")
    all_ok = True
    for ep in args.episodes:
        try:
            st = mix_episode(audio_root, ep, EPISODES[ep])
            print(
                f"  [OK] {ep}_master.wav | {st['sample_rate']}Hz {st['channels']}ch {st['codec']} | "
                f"dur={st['duration']:.3f}s | I={st['lufs']:.1f} LUFS | LRA={st['lra']:.1f} LU | "
                f"TP={st['true_peak_dbtp']:.2f} dBTP | MonoFold={st['mono_fold_db']:+.2f} dB"
            )
        except Exception as e:
            all_ok = False
            print(f"  [FAIL] {ep}: {e}", file=sys.stderr)

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
