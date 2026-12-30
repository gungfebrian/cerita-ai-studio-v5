#!/usr/bin/env python3
"""Voice-Over Production & 24fps Lip-Sync Pipeline for `01R-Empat-Menit`.

Generates SHA-256 cached Indonesian neural voice clips via `uvx edge-tts`,
applies expressive per-line acting prosody, authentic smartphone voice-memo
processing (+ bedroom fan/mic hiss bed), frame-accurate SRT alignment with
zero speaker overlap, broadcast vocal polish, 48 kHz 16-bit stereo dialogue
stems, and 24fps lip-sync RMS envelopes.
"""

from __future__ import annotations

import array
import csv
import hashlib
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import time
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Ensure Homebrew binaries (uvx, ffmpeg, ffprobe) are on PATH
HOMEBREW_BIN = "/opt/homebrew/bin"
if HOMEBREW_BIN not in os.environ.get("PATH", "").split(":"):
    os.environ["PATH"] = f"{HOMEBREW_BIN}:{os.environ.get('PATH', '')}"

PROJECT_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit")
VOICE_DIR = PROJECT_ROOT / "Audio" / "Voice"
CLIPS_DIR = VOICE_DIR / "clips"

SAMPLE_RATE = 48000
FPS = 24
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS  # Exact 2000 samples/frame

VOICES = {
    "sari": "id-ID-GadisNeural",
    "bima": "id-ID-ArdiNeural",
}

EPISODE_DURATIONS: Dict[str, float] = {
    "E01": 54.0,
    "E02": 56.0,
    "E03": 66.0,
}

# Per-line acting prosody: (episode, cue_index_1based) -> (rate, pitch, gain_db, note)
# Follows every acting direction in E01/E02/E03 Dubbing.md.
PROSODY_MAP: Dict[Tuple[str, int], Tuple[str, str, float, str]] = {
    # --- E01: Rekam · Rekor (54.0s) ---
    ("E01", 1):  ("+4%", "+2Hz",  0.0, "playful teasing opening"),
    ("E01", 2):  ("+2%", "+1Hz",  0.0, "smug goofy pride"),
    ("E01", 3):  ("+4%", "+2Hz",  0.0, "laughing on rekor"),
    ("E01", 4):  ("-5%", "-1Hz", -0.5, "earnest searching eyes"),
    ("E01", 5):  ("-2%", "+1Hz", -0.3, "pretending not afraid"),
    ("E01", 6):  ("-4%", "-1Hz", -0.5, "warm steady push to take bus"),
    ("E01", 7):  ("-6%", "-1Hz", -0.8, "vulnerable everyday question hiding fear"),
    ("E01", 8):  ("-5%", "-1Hz", -0.8, "quiet realization next week differs"),
    ("E01", 9):  ("+2%", "+1Hz",  0.0, "trying to make him laugh once more"),
    ("E01", 10): ("-3%", "+0Hz", -0.5, "intimate VO sharing small secret"),
    ("E01", 11): ("-4%", "+0Hz", -0.5, "intimate VO steady without signaling sadness"),
    ("E01", 12): ("-4%", "+0Hz", -0.3, "formal polite stranger"),
    ("E01", 13): ("+3%", "+2Hz",  0.0, "light eager offering before asked"),
    ("E01", 14): ("-4%", "+0Hz", -0.3, "formal polite stranger handing phone"),
    ("E01", 15): ("-6%", "-1Hz",  0.0, "phone memo close quiet message"),
    ("E01", 16): ("-6%", "-1Hz", -0.5, "phone memo gentle ending without defense"),
    ("E01", 17): ("-4%", "+0Hz", -0.5, "formal polite bewildered conclusion"),

    # --- E02: Rekam · Pulpen (56.0s) ---
    ("E02", 1):  ("-4%", "+0Hz", -0.3, "polite trying to grasp mistake"),
    ("E02", 2):  ("-2%", "+1Hz",  0.0, "polite incredulous looking at photo"),
    ("E02", 3):  ("-5%", "-1Hz", -0.6, "tired warm explanation"),
    ("E02", 4):  ("+2%", "+2Hz",  0.0, "surprised almost amused"),
    ("E02", 5):  ("-3%", "+0Hz", -0.4, "unfinished wry small laugh"),
    ("E02", 6):  ("-4%", "+0Hz", -0.2, "reading card hesitantly"),
    ("E02", 7):  ("+4%", "+2Hz",  0.0, "playful teasing correcting handwriting"),
    ("E02", 8):  ("-4%", "+0Hz", -0.2, "reading strange instructions aloud"),
    ("E02", 9):  ("+2%", "+1Hz", -0.2, "shy teasing smile on nyontek"),
    ("E02", 10): ("-2%", "+1Hz", -0.2, "lightly amused at himself"),
    ("E02", 11): ("-4%", "+0Hz", -0.3, "polite asking permission"),
    ("E02", 12): ("-6%", "-1Hz", -1.0, "quiet resigned already guessed"),
    ("E02", 13): ("-5%", "-1Hz",  0.0, "phone memo nervous good news"),
    ("E02", 14): ("-6%", "-1Hz", -0.3, "phone memo vulnerable night before"),
    ("E02", 15): ("-5%", "+0Hz", -0.3, "phone memo failed attempt to joke"),
    ("E02", 16): ("-6%", "-1Hz", -1.0, "vulnerable quiet confession"),

    # --- E03: Rekam · Yang Mulai Duluan (66.0s) ---
    ("E03", 1):  ("-3%", "+0Hz", -0.2, "earnest genuinely tried"),
    ("E03", 2):  ("-4%", "+0Hz", -0.4, "first time adding polite distance"),
    ("E03", 3):  ("-3%", "+1Hz", -0.3, "small unexpected hurt"),
    ("E03", 4):  ("+1%", "+1Hz",  0.0, "flashback casual asking while eating"),
    ("E03", 5):  ("+3%", "+1Hz",  0.0, "flashback bright thinks he solved it"),
    ("E03", 6):  ("+1%", "+1Hz",  0.0, "flashback wry uncomfortable with idea"),
    ("E03", 7):  ("-5%", "-1Hz", -0.6, "quiet understanding of old boundary"),
    ("E03", 8):  ("-6%", "-1Hz", -0.8, "tender holding breath after lagi"),
    ("E03", 9):  ("-6%", "-1Hz", -1.0, "vulnerable tender breaking slightly on dua tahun"),
    ("E03", 10): ("-4%", "-1Hz", -0.5, "steady quiet resolve"),
    ("E03", 11): ("-4%", "+0Hz", -0.5, "careful afraid of saying wrong thing"),
    ("E03", 12): ("-5%", "-1Hz", -0.6, "gentle firm giving choice"),
    ("E03", 13): ("-3%", "+0Hz", -0.2, "polite clear real memory"),
    ("E03", 14): ("-4%", "+0Hz", -0.2, "polite stranger slightly surprised"),
    ("E03", 15): ("-5%", "-1Hz", -0.5, "polite lingering delaying goodbye"),
    ("E03", 16): ("-4%", "+0Hz", -0.2, "polite stranger borrowing pen"),
    ("E03", 17): ("+2%", "+2Hz",  0.0, "relieved warm laugh to himself"),
    ("E03", 18): ("+4%", "+2Hz",  0.0, "bright surprised polite"),
    ("E03", 19): ("-2%", "+1Hz", -0.2, "warm fond understatement"),
    ("E03", 20): ("+4%", "+2Hz",  0.0, "innocent playful bus laugh"),
}


@dataclass
class DialogueCue:
    episode: str
    index: int          # 1-based cue number
    start: float        # seconds from ID.srt
    end: float          # seconds from ID.srt
    role_raw: str       # e.g. "Sari", "Sari (VO)", "Bima (rekaman)"
    speaker: str        # "sari" | "bima"
    mode: str           # "live" | "vo" | "phone"
    text: str           # exact spoken line
    direction: str      # acting direction from Dubbing.md
    rate: str
    pitch: str
    gain_db: float


def parse_srt_time(ts: str) -> float:
    m = re.match(r"(\d+):(\d+):(\d+),(\d+)", ts.strip())
    if not m:
        raise ValueError(f"Invalid SRT timestamp: {ts!r}")
    h, mn, s, ms = map(int, m.groups())
    return h * 3600.0 + mn * 60.0 + s + ms / 1000.0


def parse_srt(path: Path) -> List[Tuple[int, float, float, str]]:
    raw = path.read_text(encoding="utf-8").strip()
    blocks = re.split(r"\r?\n\s*\r?\n", raw)
    cues: List[Tuple[int, float, float, str]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        idx = int(lines[0])
        times = lines[1].split("-->")
        start = parse_srt_time(times[0])
        end = parse_srt_time(times[1])
        text = " ".join(lines[2:])
        cues.append((idx, start, end, text))
    return cues


def parse_dubbing_md(path: Path) -> List[Tuple[str, str, str]]:
    rows: List[Tuple[str, str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        parts = [p.strip() for p in s.strip("|").split("|")]
        if len(parts) < 4:
            continue
        if parts[0].lower() == "detik" or parts[0].startswith("---"):
            continue
        rows.append((parts[1], parts[2], parts[3]))
    return rows


def normalize_for_compare(text: str) -> str:
    t = text.replace("“", '"').replace("”", '"').replace("’", "'").replace("…", "...")
    return re.sub(r"\s+", " ", t).strip()


def role_to_speaker_mode(role_raw: str) -> Tuple[str, str]:
    r = role_raw.strip().lower()
    if r.startswith("sari"):
        speaker = "sari"
    elif r.startswith("bima"):
        speaker = "bima"
    else:
        raise ValueError(f"Unknown speaker role: {role_raw!r}")

    if "(vo)" in r:
        mode = "vo"
    elif "(rekaman)" in r:
        mode = "phone"
    else:
        mode = "live"
    return speaker, mode


def load_episode_cues(episode: str) -> List[DialogueCue]:
    ep_dir = PROJECT_ROOT / episode
    srt_cues = parse_srt(ep_dir / "ID.srt")
    dub_rows = parse_dubbing_md(ep_dir / "Dubbing.md")

    if len(srt_cues) != len(dub_rows):
        raise RuntimeError(
            f"{episode}: SRT cue count ({len(srt_cues)}) != Dubbing.md count ({len(dub_rows)})"
        )

    result: List[DialogueCue] = []
    for (idx, start, end, srt_text), (role_raw, dub_text, direction) in zip(srt_cues, dub_rows):
        if normalize_for_compare(srt_text) != normalize_for_compare(dub_text):
            raise RuntimeError(
                f"{episode} L{idx:02d} text mismatch: SRT={srt_text!r} vs Dubbing={dub_text!r}"
            )
        speaker, mode = role_to_speaker_mode(role_raw)
        rate, pitch, gain_db, _ = PROSODY_MAP.get(
            (episode, idx), ("+0%", "+0Hz", 0.0, "default")
        )
        result.append(
            DialogueCue(
                episode=episode,
                index=idx,
                start=start,
                end=end,
                role_raw=role_raw,
                speaker=speaker,
                mode=mode,
                text=srt_text,
                direction=direction,
                rate=rate,
                pitch=pitch,
                gain_db=gain_db,
            )
        )
    return result


def run_cmd(cmd: List[str], desc: str) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({desc}): {' '.join(cmd)}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def spoken_tts_text(text: str) -> str:
    # Prevent Indonesian neural TTS from reading nickname "Ri" as acronym "R.I." (Republik Indonesia)
    return re.sub(r"\bRi\b", "Rii", text)


def tts_cache_path(cue: DialogueCue) -> Path:
    voice = VOICES[cue.speaker]
    spoken = spoken_tts_text(cue.text)
    sig = f"{voice}|{cue.rate}|{cue.pitch}|{spoken}"
    h = hashlib.sha256(sig.encode("utf-8")).hexdigest()[:16]
    return CLIPS_DIR / f"{cue.episode}_L{cue.index:02d}_{cue.speaker}_{cue.mode}_{h}.mp3"


def ensure_tts_clip(cue: DialogueCue) -> Tuple[Path, bool]:
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = tts_cache_path(cue)
    if out_path.exists() and out_path.stat().st_size > 512:
        return out_path, True  # cache hit

    voice = VOICES[cue.speaker]
    spoken = spoken_tts_text(cue.text)
    tmp_out = out_path.with_suffix(".mp3.part")
    cmd = [
        f"{HOMEBREW_BIN}/uvx",
        "edge-tts",
        "--no-progress",
        f"--voice={voice}",
        f"--rate={cue.rate}",
        f"--pitch={cue.pitch}",
        f"--text={spoken}",
        f"--write-media={tmp_out}",
    ]

    last_err: Optional[Exception] = None
    for attempt in range(1, 4):
        try:
            run_cmd(cmd, f"edge-tts {cue.episode} L{cue.index:02d}")
            if tmp_out.exists() and tmp_out.stat().st_size > 512:
                tmp_out.replace(out_path)
                return out_path, False
            raise RuntimeError("Generated TTS file missing or too small")
        except Exception as exc:
            last_err = exc
            if tmp_out.exists():
                tmp_out.unlink()
            if attempt < 3:
                time.sleep(1.5 * attempt)
    raise RuntimeError(f"Failed TTS for {cue.episode} L{cue.index:02d}: {last_err}")


def read_mono_wav_floats(path: Path) -> array.array:
    with wave.open(str(path), "rb") as wf:
        if wf.getnchannels() != 1 or wf.getsampwidth() != 2 or wf.getframerate() != SAMPLE_RATE:
            raise ValueError(
                f"Expected 48kHz 16-bit mono WAV at {path}, got "
                f"{wf.getframerate()}Hz {wf.getnchannels()}ch {wf.getsampwidth()*8}bit"
            )
        raw = wf.readframes(wf.getnframes())
    pcm = array.array("h")
    pcm.frombytes(raw)
    if sys.byteorder != "little":
        pcm.byteswap()
    out = array.array("f", (s / 32768.0 for s in pcm))
    return out


def write_stereo_wav_floats(path: Path, left: array.array, right: array.array) -> None:
    n = len(left)
    interleaved = array.array("h", [0]) * (n * 2)
    for i in range(n):
        lv = left[i]
        rv = right[i]
        if lv > 0.9999:
            lv = 0.9999
        elif lv < -0.9999:
            lv = -0.9999
        if rv > 0.9999:
            rv = 0.9999
        elif rv < -0.9999:
            rv = -0.9999
        interleaved[2 * i] = int(round(lv * 32767.0))
        interleaved[2 * i + 1] = int(round(rv * 32767.0))
    if sys.byteorder != "little":
        interleaved.byteswap()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(interleaved.tobytes())


def compute_active_rms(samples: array.array, gate: float = 0.012) -> float:
    sq_sum = 0.0
    count = 0
    for s in samples:
        if abs(s) >= gate:
            sq_sum += s * s
            count += 1
    if count == 0:
        sq_sum = sum(s * s for s in samples)
        count = max(1, len(samples))
    return math.sqrt(sq_sum / count)


def build_phone_hiss_bed(duration_sec: float, target_dbfs: float, tmp_dir: Path, idx: int) -> array.array:
    """Generate authentic smartphone bedroom-fan / mic preamp floor at target_dbfs."""
    bed_wav = tmp_dir / f"phone_bed_{idx}.wav"
    cmd = [
        f"{HOMEBREW_BIN}/ffmpeg",
        "-hide_banner",
        "-loglevel", "error",
        "-y",
        "-f", "lavfi",
        "-i", f"anoisesrc=c=pink:r={SAMPLE_RATE}:d={duration_sec:.4f}:s={41 + idx}",
        "-af", "highpass=f=240,lowpass=f=3200,equalizer=f=310:t=q:w=1.1:g=3.0",
        "-ar", str(SAMPLE_RATE),
        "-ac", "1",
        "-c:a", "pcm_s16le",
        str(bed_wav),
    ]
    run_cmd(cmd, f"generate phone hiss bed {idx}")
    samples = read_mono_wav_floats(bed_wav)
    n = len(samples)
    if n == 0:
        return samples

    # Normalize bed RMS accurately to target_dbfs (e.g. -38 dBFS)
    cur_rms = math.sqrt(sum(s * s for s in samples) / n)
    target_rms = 10.0 ** (target_dbfs / 20.0)
    scale = (target_rms / cur_rms) if cur_rms > 1e-9 else 0.0

    fade_in_n = min(n // 4, int(0.045 * SAMPLE_RATE))
    fade_out_n = min(n // 4, int(0.065 * SAMPLE_RATE))

    for i in range(n):
        env = 1.0
        if i < fade_in_n:
            env = i / max(1, fade_in_n)
        elif i >= n - fade_out_n:
            env = (n - 1 - i) / max(1, fade_out_n)
        samples[i] = samples[i] * scale * env

    return samples


def tighten_internal_pauses(
    samples: array.array,
    max_pause_sec: float,
    threshold: float = 0.0079,  # ~ -42 dBFS
) -> array.array:
    """Cap unnaturally long internal TTS dead-air pauses with click-free crossfade."""
    frame_len = int(0.010 * SAMPLE_RATE)  # 10ms = 480 samples
    n = len(samples)
    num_frames = n // frame_len
    if num_frames < 10:
        return samples

    # Identify silent 10ms frames
    is_silent = [False] * num_frames
    for f in range(num_frames):
        s0 = f * frame_len
        sq = 0.0
        for i in range(s0, s0 + frame_len):
            v = samples[i]
            sq += v * v
        if math.sqrt(sq / frame_len) < threshold:
            is_silent[f] = True

    # Locate internal silent runs (strictly bounded by speech on both sides)
    max_pause_samples = int(round(max_pause_sec * SAMPLE_RATE))
    xfade_samples = int(0.015 * SAMPLE_RATE)  # 15ms crossfade

    runs: List[Tuple[int, int]] = []
    f = 0
    while f < num_frames:
        if is_silent[f]:
            f0 = f
            while f < num_frames and is_silent[f]:
                f += 1
            f1 = f
            # Strictly internal (speech before and speech after)
            if f0 > 0 and f1 < num_frames:
                s0 = f0 * frame_len
                s1 = f1 * frame_len
                if (s1 - s0) > max_pause_samples:
                    runs.append((s0, s1))
        else:
            f += 1

    if not runs:
        return samples

    out = array.array("f")
    cursor = 0
    for s0, s1 in runs:
        keep_left = max(xfade_samples, max_pause_samples // 2)
        keep_right = max(xfade_samples, max_pause_samples - keep_left)
        cut_start = s0 + keep_left
        cut_end = s1 - keep_right
        if cut_end <= cut_start + xfade_samples:
            continue

        # Append speech + decay tail up to cut_start - xfade_samples
        out.extend(samples[cursor : cut_start - xfade_samples])
        # Crossfade splice across xfade_samples
        for k in range(xfade_samples):
            t = k / max(1, xfade_samples - 1)
            a = samples[cut_start - xfade_samples + k]
            b = samples[cut_end - xfade_samples + k]
            out.append(a * (1.0 - t) + b * t)
        cursor = cut_end

    out.extend(samples[cursor:])
    return out


def write_mono_wav_floats(path: Path, samples: array.array) -> None:
    pcm = array.array("h", [0]) * len(samples)
    for i, v in enumerate(samples):
        if v > 0.9999:
            v = 0.9999
        elif v < -0.9999:
            v = -0.9999
        pcm[i] = int(round(v * 32767.0))
    if sys.byteorder != "little":
        pcm.byteswap()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def process_clip(
    mp3_path: Path,
    cue: DialogueCue,
    next_start: float,
    episode_duration: float,
    tmp_dir: Path,
) -> Tuple[array.array, float, float, float]:
    """Trim silence, tighten robotic TTS pauses, fit SRT timing with zero overlap, apply EQ/dynamics.

    Returns (mono_samples, trimmed_dur, final_dur, atempo_used).
    """
    trimmed_wav = tmp_dir / f"{cue.episode}_L{cue.index:02d}_trim.wav"
    # Reverse-based end trimming preserves all internal pauses (ellipses, periods) cleanly.
    trim_filter = (
        "silenceremove=start_periods=1:start_duration=0:start_threshold=-42dB:start_silence=0.04,"
        "areverse,"
        "silenceremove=start_periods=1:start_duration=0:start_threshold=-42dB:start_silence=0.05,"
        "areverse"
    )
    run_cmd(
        [
            f"{HOMEBREW_BIN}/ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-y",
            "-i", str(mp3_path),
            "-af", trim_filter,
            "-ar", str(SAMPLE_RATE),
            "-ac", "1",
            "-c:a", "pcm_s16le",
            str(trimmed_wav),
        ],
        f"trim {cue.episode} L{cue.index:02d}",
    )

    trim_samples = read_mono_wav_floats(trimmed_wav)
    if len(trim_samples) / SAMPLE_RATE < 0.10:
        raise RuntimeError(f"Trimmed clip unexpectedly empty for {cue.episode} L{cue.index:02d}")

    # Step 1: Always cap overly robotic >0.45s neural-TTS sentence gaps to natural 0.36s
    win_dur = cue.end - cue.start
    gap_to_next = next_start - cue.end
    hard_end = min(episode_duration - 0.05, next_start - 0.05)
    max_window = max(0.20, hard_end - cue.start)

    trim_samples = tighten_internal_pauses(trim_samples, max_pause_sec=0.36)
    trimmed_dur = len(trim_samples) / SAMPLE_RATE

    # Step 2: If clip still exceeds SRT window, tighten internal pauses cleanly before speeding up speech
    if trimmed_dur > win_dur:
        for cap_sec in (0.24, 0.16, 0.11):
            trim_samples = tighten_internal_pauses(trim_samples, max_pause_sec=cap_sec)
            trimmed_dur = len(trim_samples) / SAMPLE_RATE
            if trimmed_dur <= win_dur * 1.12:
                break

    # Write tightened mono clip back for ffmpeg role processing
    tight_wav = tmp_dir / f"{cue.episode}_L{cue.index:02d}_tight.wav"
    write_mono_wav_floats(tight_wav, trim_samples)

    # Step 3: Determine gentle tempo fit (prefer <= 1.18, strictly <= 1.25, zero overlap)
    atempo = 1.0
    if trimmed_dur > win_dur:
        raw_tempo = trimmed_dur / win_dur
        if raw_tempo <= 1.18:
            atempo = raw_tempo
        elif gap_to_next >= 0.20:
            # Extend end by up to 0.15s ONLY when next cue is at least 0.20s away
            ext_win = min(win_dur + 0.15, max_window)
            atempo = min(1.25, trimmed_dur / ext_win)
        else:
            atempo = min(1.25, raw_tempo)
        atempo = max(1.0, atempo)

    # Compute normalization gain so Sari & Bima sit evenly around -15.0 dBFS active RMS
    active_rms = compute_active_rms(trim_samples)
    target_rms = 10.0 ** (-15.0 / 20.0)
    norm_db = 20.0 * math.log10(target_rms / max(active_rms, 1e-6))
    norm_db = max(-9.0, min(9.0, norm_db))
    total_gain_db = norm_db + cue.gain_db

    # Build role-specific filter chain
    filters: List[str] = []
    if atempo > 1.002:
        filters.append(f"atempo={atempo:.5f}")

    if cue.mode == "vo":
        filters.append(f"volume={total_gain_db:.2f}dB")
        filters.append(
            "highpass=f=90,equalizer=f=220:t=q:w=1.2:g=2.5,equalizer=f=3200:t=q:w=1.4:g=1.5"
        )
    elif cue.mode == "phone":
        filters.append(f"volume={total_gain_db:.2f}dB")
        filters.append(
            "highpass=f=360,lowpass=f=3400,"
            "acompressor=threshold=-20dB:ratio=3:attack=5:release=60,"
            "volume=0.88"
        )
    else:
        filters.append(f"volume={total_gain_db:.2f}dB")

    proc_wav = tmp_dir / f"{cue.episode}_L{cue.index:02d}_proc.wav"
    run_cmd(
        [
            f"{HOMEBREW_BIN}/ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-y",
            "-i", str(tight_wav),
            "-af", ",".join(filters),
            "-ar", str(SAMPLE_RATE),
            "-ac", "1",
            "-c:a", "pcm_s16le",
            str(proc_wav),
        ],
        f"process {cue.episode} L{cue.index:02d}",
    )

    samples = read_mono_wav_floats(proc_wav)

    # Verify clip fits cleanly before next cue without truncating words
    max_samples = int(math.floor(max_window * SAMPLE_RATE))
    if len(samples) > max_samples:
        raise RuntimeError(
            f"{cue.episode} L{cue.index:02d} still exceeds max window "
            f"({len(samples)/SAMPLE_RATE:.3f}s > {max_window:.3f}s)!"
        )

    # Smooth micro-fades (8ms in, 15ms out) to prevent any boundary clicks
    n = len(samples)
    fi = min(n // 4, int(0.008 * SAMPLE_RATE))
    fo = min(n // 4, int(0.015 * SAMPLE_RATE))
    for i in range(fi):
        samples[i] *= i / max(1, fi)
    for i in range(fo):
        samples[n - 1 - i] *= i / max(1, fo)

    final_dur = len(samples) / SAMPLE_RATE
    return samples, trimmed_dur, final_dur, atempo


def mix_into(dest: array.array, src: array.array, start_sample: int) -> None:
    n_dest = len(dest)
    n_src = len(src)
    end_idx = min(n_dest, start_sample + n_src)
    if start_sample >= n_dest or end_idx <= 0:
        return
    s0 = max(0, start_sample)
    src_off = s0 - start_sample
    for i in range(s0, end_idx):
        dest[i] += src[src_off + (i - s0)]


def compute_lipsync_channel(stem: array.array, num_frames: int) -> List[float]:
    raw_rms: List[float] = []
    active_vals: List[float] = []

    for f in range(num_frames):
        s0 = f * SAMPLES_PER_FRAME
        s1 = s0 + SAMPLES_PER_FRAME
        sq = 0.0
        for i in range(s0, s1):
            v = stem[i]
            sq += v * v
        rms = math.sqrt(sq / SAMPLES_PER_FRAME)
        if rms < 0.0025:
            rms = 0.0
        else:
            active_vals.append(rms)
        raw_rms.append(rms)

    if not active_vals:
        return [0.0] * num_frames

    # Normalize by 96th percentile of active speech RMS for expressive dynamic mouth range
    active_sorted = sorted(active_vals)
    p96_idx = min(len(active_sorted) - 1, int(0.96 * (len(active_sorted) - 1)))
    ref = max(active_sorted[p96_idx], 1e-5)

    # Fast attack, natural jaw release smoothing
    smoothed: List[float] = [0.0] * num_frames
    prev = 0.0
    for f, r in enumerate(raw_rms):
        norm = min(1.0, r / ref)
        # Gentle gamma curve so conversational speech reads clearly on 3D lips
        shaped = (norm ** 0.82) if norm > 0.0 else 0.0
        alpha = 0.70 if shaped >= prev else 0.42
        val = prev + alpha * (shaped - prev)
        if shaped == 0.0 and val < 0.008:
            val = 0.0
        smoothed[f] = min(1.0, max(0.0, val))
        prev = smoothed[f]

    return smoothed


def produce_episode(episode: str) -> Dict[str, object]:
    duration = EPISODE_DURATIONS[episode]
    total_samples = int(round(duration * SAMPLE_RATE))
    num_frames = int(round(duration * FPS))
    cues = load_episode_cues(episode)

    print(f"\n=== {episode} ({duration:.1f}s · {num_frames} frames · {len(cues)} cues) ===")

    # Isolated mono stems
    master_mono = array.array("f", [0.0]) * total_samples
    sari_live_stem = array.array("f", [0.0]) * total_samples
    bima_live_stem = array.array("f", [0.0]) * total_samples
    phone_audio_stem = array.array("f", [0.0]) * total_samples

    cache_hits = 0
    cache_misses = 0
    placed_ranges: List[Tuple[DialogueCue, float, float, float]] = []

    with tempfile.TemporaryDirectory(prefix=f"voice_{episode}_") as tmp_str:
        tmp_dir = Path(tmp_str)

        for idx, cue in enumerate(cues):
            mp3_path, was_cached = ensure_tts_clip(cue)
            if was_cached:
                cache_hits += 1
            else:
                cache_misses += 1

            next_start = cues[idx + 1].start if (idx + 1 < len(cues)) else duration
            samples, trim_dur, final_dur, atempo = process_clip(
                mp3_path=mp3_path,
                cue=cue,
                next_start=next_start,
                episode_duration=duration,
                tmp_dir=tmp_dir,
            )

            start_sample = int(round(cue.start * SAMPLE_RATE))
            placed_end = cue.start + final_dur
            placed_ranges.append((cue, cue.start, placed_end, atempo))

            # Verify zero overlap
            if idx + 1 < len(cues) and placed_end > next_start + 1e-4:
                raise RuntimeError(
                    f"OVERLAP in {episode} L{cue.index:02d}: ends {placed_end:.3f}s > next {next_start:.3f}s"
                )

            # Mix into master + appropriate lip-sync stem
            mix_into(master_mono, samples, start_sample)
            if cue.mode == "live" and cue.speaker == "sari":
                mix_into(sari_live_stem, samples, start_sample)
            elif cue.mode == "live" and cue.speaker == "bima":
                mix_into(bima_live_stem, samples, start_sample)
            elif cue.mode == "phone":
                mix_into(phone_audio_stem, samples, start_sample)

            win_dur = cue.end - cue.start
            tag = "CACHE" if was_cached else "GEN  "
            tempo_str = f"atempo={atempo:.2f}" if atempo > 1.002 else "atempo=1.00"
            print(
                f"  [{tag}] L{cue.index:02d} {cue.start:5.2f}–{placed_end:5.2f}s "
                f"(win {win_dur:4.2f}s, trim {trim_dur:4.2f}s, {tempo_str}) "
                f"[{cue.role_raw:14s}] {cue.text}"
            )

        # Add continuous smartphone room-fan / mic hiss bed (-38 dBFS) for contiguous phone blocks
        # Starts 0.25s before first recorded line (matching E02/Naskah.md)
        phone_blocks: List[Tuple[float, float]] = []
        i = 0
        while i < len(placed_ranges):
            cue, st, en, _ = placed_ranges[i]
            if cue.mode == "phone":
                block_start = max(0.0, st - 0.25)
                block_end = en
                j = i + 1
                while j < len(placed_ranges) and placed_ranges[j][0].mode == "phone":
                    block_end = placed_ranges[j][2]
                    j += 1
                next_live_start = placed_ranges[j][1] if j < len(placed_ranges) else duration
                block_end = min(block_end + 0.12, next_live_start - 0.06, duration - 0.02)
                if block_end > block_start:
                    phone_blocks.append((block_start, block_end))
                i = j
            else:
                i += 1

        for b_idx, (b_start, b_end) in enumerate(phone_blocks):
            bed_dur = b_end - b_start
            bed_samples = build_phone_hiss_bed(bed_dur, target_dbfs=-38.0, tmp_dir=tmp_dir, idx=b_idx)
            mix_into(master_mono, bed_samples, int(round(b_start * SAMPLE_RATE)))
            print(f"  [PHONE BED] {b_start:5.2f}–{b_end:5.2f}s ({bed_dur:.2f}s @ -38 dBFS pink/fan floor)")

        # Write pre-master dual-mono stereo WAV inside temp dir
        premaster_wav = tmp_dir / f"{episode}_premaster.wav"
        write_stereo_wav_floats(premaster_wav, master_mono, master_mono)

        # Apply master vocal polish EQ + dynamics + true -1.5 dBFS limiter (level=false, latency=true)
        out_wav = VOICE_DIR / f"{episode}_dialogue.wav"
        polish_filter = (
            "highpass=f=85,"
            "equalizer=f=2800:t=q:w=1.5:g=2.0,"
            "acompressor=threshold=-18dB:ratio=2.5:attack=8:release=90,"
            "alimiter=limit=-1.5dB:level=false:latency=true,"
            f"apad=whole_len={total_samples},"
            f"atrim=end_sample={total_samples}"
        )
        run_cmd(
            [
                f"{HOMEBREW_BIN}/ffmpeg",
                "-hide_banner",
                "-loglevel", "error",
                "-y",
                "-i", str(premaster_wav),
                "-af", polish_filter,
                "-ar", str(SAMPLE_RATE),
                "-ac", "2",
                "-c:a", "pcm_s16le",
                "-map_metadata", "-1",
                str(out_wav),
            ],
            f"master polish {episode}",
        )

    # Compute 24fps lip-sync envelopes from isolated stems
    sari_env = compute_lipsync_channel(sari_live_stem, num_frames)
    bima_env = compute_lipsync_channel(bima_live_stem, num_frames)
    phone_env = compute_lipsync_channel(phone_audio_stem, num_frames)

    # Hard zero-mask guarantee: VO & phone never move live lips, and speakers never overlap
    for cue, st, en, _ in placed_ranges:
        f0 = max(0, int(math.floor(st * FPS)))
        f1 = min(num_frames, int(math.ceil(en * FPS)))
        if cue.mode in ("vo", "phone") and cue.speaker == "sari":
            for f in range(f0, f1):
                sari_env[f] = 0.0
        if cue.mode == "phone" and cue.speaker == "bima":
            for f in range(f0, f1):
                bima_env[f] = 0.0
        if cue.mode == "live" and cue.speaker == "bima":
            for f in range(f0, f1):
                sari_env[f] = 0.0
        if cue.mode == "live" and cue.speaker == "sari":
            for f in range(f0, f1):
                bima_env[f] = 0.0

    out_csv = VOICE_DIR / f"{episode}_lipsync.csv"
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["frame", "sari_live", "bima_live", "phone_audio"])
        for f in range(num_frames):
            writer.writerow([
                f,
                f"{sari_env[f]:.3f}",
                f"{bima_env[f]:.3f}",
                f"{phone_env[f]:.3f}",
            ])

    return {
        "episode": episode,
        "wav": str(out_wav),
        "csv": str(out_csv),
        "cues": len(cues),
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "max_atempo": max(t for _, _, _, t in placed_ranges),
    }


def main() -> int:
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    episodes = sys.argv[1:] if len(sys.argv) > 1 else ["E01", "E02", "E03"]
    summaries = []
    for ep in episodes:
        if ep not in EPISODE_DURATIONS:
            raise ValueError(f"Unknown episode: {ep}")
        summaries.append(produce_episode(ep))

    print("\n=== Production Summary ===")
    for s in summaries:
        print(
            f"  {s['episode']}: {s['cues']} cues | cache hits={s['cache_hits']} "
            f"new={s['cache_misses']} | max_atempo={s['max_atempo']:.3f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
