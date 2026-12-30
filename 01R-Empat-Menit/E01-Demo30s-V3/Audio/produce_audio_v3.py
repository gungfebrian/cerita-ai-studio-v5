#!/usr/bin/env python3
"""
Production Audio Pipeline for 01R · Empat Menit — E01 Demo 30s V3.
1. Uses locked VoxCPM2-4bit MLX (48 kHz) with character reference anchors
   (Sari_Anchor & Bima_Anchor from user-approved auditions) so identity stays
   100% consistent across playful, warm, stranger, voice-memo, and heartbreak beats.
2. Applies cinema phone-memo bandpass EQ (350-3400 Hz) to Bima's pre-recorded memo.
3. Synthesizes coastal Pulau Lamat ambience, tactile Foley, warm acoustic guitar/Rhodes
   -> DEAD_SILENCE on 04:01 -> Peredaan cello -> rising Re-Hook swell.
4. Masters to -15.0 LUFS / -1.0 dBTP via ffmpeg loudnorm and exports timeline_v3.json
   + E01_v3_lipsync_30fps.csv for millisecond-accurate 3D Swift/Metal sync.
"""
import gc
import json
import math
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal
import mlx.core as mx
from mlx_audio.tts.utils import load_model

SR = 48000
FPS = 30
MODEL_ID = "mlx-community/VoxCPM2-4bit"

PROJECT_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit")
AUDITION_DIR = PROJECT_ROOT / "Audio" / "Audition-VoxCPM2"
V3_AUDIO_DIR = PROJECT_ROOT / "E01-Demo30s-V3" / "Audio"
CLIPS_DIR = V3_AUDIO_DIR / "clips"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)

SARI_HEARTBREAK_APPROVED = AUDITION_DIR / "02_Sari_Heartbreak_VoxCPM2.wav"
BIMA_WARM_APPROVED = AUDITION_DIR / "03_Bima_Warm_VoxCPM2.wav"

# Dialogue specification: (id, speaker, reuse_path_or_None, anchor_key, instruct, text, sub_display, fx)
LINES = [
    (
        "L01_Sari_Hook",
        "sari",
        None,
        "sari",
        "warm smiling playful teasing Indonesian young woman, clear friendly close-mic conversational tone, lighthearted and lively, not shouting",
        "Beli air di sini, bayarnya ingatan. Berapa lama kamu naksir aku lagi?",
        "Beli air = bayar ingatan.\nBerapa lama kamu naksir aku lagi?",
        None,
    ),
    (
        "L02_Bima_Bet",
        "bima",
        None,
        "bima",
        "warm fond smiling Indonesian young man, relaxed playful chuckle at start then gentle sincere concern, conversational close-mic",
        "Empat menit lah, rekor tuh! Tapi Rii... kalau aku nggak nyamperin, naik bus duluan ya.",
        "Empat menit lah, rekor tuh!\nKalau aku nggak nyamperin, naik bus duluan ya.",
        None,
    ),
    (
        "L03_Sari_VO",
        "sari",
        None,
        "sari",
        "warm confident smiling Indonesian young woman voiceover, relaxed playful rhythm softening into faint doubt on the last words",
        "Biasanya belum empat menit... dia udah balik minjem pulpen.",
        "Biasanya belum empat menit…\ndia udah balik minjem pulpen.",
        None,
    ),
    (
        "L04_Bima_Stranger",
        "bima",
        None,
        "bima",
        "polite detached Indonesian young man talking to a total stranger, calm courteous flat distance, slow measured pace, zero warmth",
        "Permisi... Mbak Sari, ya?",
        "Permisi… Mbak Sari, ya?",
        None,
    ),
    (
        "L05_Sari_Pen",
        "sari",
        None,
        "sari",
        "Indonesian young woman starting bright hopeful then stopping abruptly mid-word in stunned quiet hesitation",
        "Pulpen? Nih...",
        "Pulpen? Nih…",
        None,
    ),
    (
        "L06_Bima_Memo",
        "bima_memo",
        None,
        "bima",
        "Indonesian young man speaking quietly into a voice memo, tired vulnerable resigned soft sigh, slow intimate heartbreak",
        "Rii, ini aku yang tadi pagi... kita putus, ya.",
        "🎙 \"Ri, ini aku yang tadi pagi…\nkita putus, ya.\"",
        "phone_memo",
    ),
    (
        "L07_Bima_Confused",
        "bima",
        None,
        "bima",
        "polite genuinely puzzled Indonesian young man talking to a stranger, gentle innocent confusion, slow and quiet",
        "Maaf... emang kita pacaran?",
        "Maaf… emang kita pacaran?",
        None,
    ),
    (
        "L08_Sari_Heartbreak",
        "sari",
        SARI_HEARTBREAK_APPROVED,
        "sari",
        "soft quiet trembling heartbroken Indonesian young woman",
        "Aku nggak nyangka... dia beneran mau mutusin aku.",
        "Aku nggak nyangka…\ndia beneran mau mutusin aku.",
        None,
    ),
]


def trim_silence(wav: np.ndarray, sr: int = SR, thresh_db: float = -40.0, pad_ms: float = 45.0) -> np.ndarray:
    if wav.size == 0:
        return wav
    thresh = 10.0 ** (thresh_db / 20.0) * max(float(np.max(np.abs(wav))), 1e-5)
    above = np.where(np.abs(wav) > thresh)[0]
    if above.size == 0:
        return wav
    pad = int(sr * pad_ms / 1000.0)
    s = max(0, int(above[0]) - pad)
    e = min(len(wav), int(above[-1]) + pad)
    out = wav[s:e].copy()
    # Short de-click fade
    f = min(int(sr * 0.012), len(out) // 4)
    if f > 1:
        out[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
        out[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return out


def normalize_rms(wav: np.ndarray, target_dbfs: float = -18.5, max_peak: float = 0.88) -> np.ndarray:
    rms = float(np.sqrt(np.mean(wav ** 2) + 1e-12))
    target = 10.0 ** (target_dbfs / 20.0)
    gain = target / rms
    out = wav * gain
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    if peak > max_peak:
        out *= max_peak / peak
    return out.astype(np.float32)


def apply_phone_memo_fx(wav: np.ndarray, sr: int = SR) -> np.ndarray:
    """Authentic smartphone speaker EQ (350-3400 Hz bandpass + mid presence + micro sat + faint hiss)."""
    sos = signal.butter(4, [350.0, 3400.0], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfiltfilt(sos, wav.astype(np.float64))
    # Presence bump ~1.6 kHz
    b_p, a_p = signal.butter(2, [1200.0, 2200.0], btype="bandpass", fs=sr)
    y = y + 0.32 * signal.filtfilt(b_p, a_p, y)
    # Soft phone speaker compression / saturation
    y = np.tanh(y * 1.65) / 1.45
    # Subtle voice-memo mic floor hiss
    rng = np.random.default_rng(42)
    hiss = rng.normal(0.0, 0.0022, size=len(y))
    hiss = signal.sosfilt(sos, hiss)
    y = (y + hiss).astype(np.float32)
    return normalize_rms(y, target_dbfs=-20.5, max_peak=0.78)


def synth_all_voices() -> dict:
    sari_ref_np, _ = sf.read(str(SARI_HEARTBREAK_APPROVED), dtype="float32")
    bima_ref_np, _ = sf.read(str(BIMA_WARM_APPROVED), dtype="float32")
    if sari_ref_np.ndim > 1:
        sari_ref_np = sari_ref_np.mean(axis=1)
    if bima_ref_np.ndim > 1:
        bima_ref_np = bima_ref_np.mean(axis=1)

    t0 = time.perf_counter()
    print(f"[VoxCPM2] Loading {MODEL_ID} once for all lines...")
    model = load_model(MODEL_ID)
    print(f"[VoxCPM2] Loaded in {time.perf_counter() - t0:.2f}s (sr={model.sample_rate})")

    # Build a clean neutral-warm Sari anchor from approved Sari timbre so playful lines are bright & natural
    sari_ref_mx = mx.array(sari_ref_np)
    bima_ref_mx = mx.array(bima_ref_np)

    results = {}
    for line_id, speaker, reuse_path, anchor_key, instruct, text, sub_display, fx in LINES:
        out_path = CLIPS_DIR / f"{line_id}.wav"
        if reuse_path is not None and reuse_path.is_file():
            wav, sr = sf.read(str(reuse_path), dtype="float32")
            if wav.ndim > 1:
                wav = wav.mean(axis=1)
            wav = trim_silence(wav, sr)
            wav = normalize_rms(wav, target_dbfs=-19.0, max_peak=0.84)
            sf.write(str(out_path), wav, sr, subtype="PCM_16")
            print(f"[REUSE] {line_id}: {len(wav)/sr:.2f}s (user-approved take)")
        else:
            ct0 = time.perf_counter()
            ref_mx = sari_ref_mx if anchor_key == "sari" else bima_ref_mx
            chunks = []
            sr = model.sample_rate
            for res in model.generate(
                text=text,
                ref_audio=ref_mx,
                instruct=instruct,
                inference_timesteps=16,
                cfg_value=2.2,
                max_tokens=520,
            ):
                chunks.append(np.asarray(res.audio, dtype=np.float32).reshape(-1))
                if getattr(res, "sample_rate", None):
                    sr = res.sample_rate
            wav = np.concatenate(chunks) if chunks else np.zeros(int(sr * 0.5), dtype=np.float32)
            wav = trim_silence(wav, sr)
            if fx == "phone_memo":
                wav = apply_phone_memo_fx(wav, sr)
            else:
                target_db = -18.0 if speaker in ("sari", "bima") else -19.5
                if line_id == "L04_Bima_Stranger" or line_id == "L07_Bima_Confused":
                    target_db = -19.0
                wav = normalize_rms(wav, target_dbfs=target_db, max_peak=0.86)
            sf.write(str(out_path), wav, sr, subtype="PCM_16")
            print(f"[GEN]   {line_id}: {len(wav)/sr:.2f}s (took {time.perf_counter()-ct0:.2f}s)")
            del chunks
            gc.collect()
            mx.clear_cache()

        results[line_id] = {
            "id": line_id,
            "speaker": speaker,
            "path": str(out_path),
            "duration": round(len(wav) / float(SR), 3),
            "wav": wav,
            "text": text,
            "sub_display": sub_display,
            "fx": fx,
        }

    del model
    gc.collect()
    mx.clear_cache()
    return results


def place_stereo(buf: np.ndarray, mono: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(start_s * SR))
    if i0 >= len(buf) or mono.size == 0:
        return
    i1 = min(len(buf), i0 + len(mono))
    n = i1 - i0
    if n <= 0:
        return
    # Equal-power pan (-1..+1)
    ang = (pan + 1.0) * 0.25 * math.pi
    gl = gain * math.cos(ang)
    gr = gain * math.sin(ang)
    seg = mono[:n]
    buf[i0:i1, 0] += seg * gl
    buf[i0:i1, 1] += seg * gr


def synth_metal_click(sr: int = SR, freq: float = 2150.0, dur: float = 0.085) -> np.ndarray:
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    env = np.exp(-t * 58.0)
    y = (
        0.55 * np.sin(2 * np.pi * freq * t)
        + 0.30 * np.sin(2 * np.pi * (freq * 1.71) * t)
        + 0.20 * np.sin(2 * np.pi * (freq * 2.83) * t)
    ) * env
    rng = np.random.default_rng(7)
    imp = rng.normal(0.0, 0.35, size=len(t)) * np.exp(-t * 160.0)
    return ((y + imp) * 0.55).astype(np.float32)


def synth_water_surge(sr: int = SR, dur: float = 1.15) -> np.ndarray:
    rng = np.random.default_rng(19)
    n = int(sr * dur)
    t = np.arange(n, dtype=np.float64) / sr
    noise = rng.normal(0.0, 1.0, size=n)
    sos = signal.butter(3, [480.0, 3800.0], btype="bandpass", fs=sr, output="sos")
    w = signal.sosfilt(sos, noise)
    # Rising jerrycan fill resonance
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 0.7
    bubble = 0.25 * np.sin(2 * np.pi * (520.0 + 380.0 * t / dur) * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 14.0 * t))
    return ((w * 0.24 + bubble * 0.14) * env).astype(np.float32)


def synth_tick(sr: int = SR, hi: bool = True) -> np.ndarray:
    dur = 0.032
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    f = 3400.0 if hi else 2750.0
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 145.0) * 0.24).astype(np.float32)


def synth_red_chime(sr: int = SR) -> np.ndarray:
    dur = 0.38
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    # Tense muted electronic low-high alert (not cartoonish!)
    y = (0.55 * np.sin(2 * np.pi * 880.0 * t) + 0.45 * np.sin(2 * np.pi * 622.25 * t)) * np.exp(-t * 9.5)
    return (y * 0.26).astype(np.float32)


def synth_sub_drop(sr: int = SR, dur: float = 1.25) -> np.ndarray:
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    freq = 64.0 * np.exp(-t * 0.75) + 38.0
    phase = 2 * np.pi * np.cumsum(freq) / sr
    env = np.minimum(t / 0.02, 1.0) * np.exp(-t * 2.4)
    return (np.sin(phase) * env * 0.42).astype(np.float32)


def synth_pen_drop(sr: int = SR) -> np.ndarray:
    """Hollow wooden bench pen drop: clack - tink - mini-roll."""
    dur = 0.65
    y = np.zeros(int(sr * dur), dtype=np.float32)
    hits = [(0.00, 1.0, 1650.0, 520.0), (0.14, 0.52, 1890.0, 560.0), (0.25, 0.26, 2100.0, 610.0), (0.34, 0.12, 2240.0, 630.0)]
    for offset, amp, f_plastic, f_wood in hits:
        i0 = int(offset * sr)
        n = int(0.065 * sr)
        t = np.arange(n, dtype=np.float64) / sr
        hit = (
            0.55 * np.sin(2 * np.pi * f_plastic * t) * np.exp(-t * 95.0)
            + 0.45 * np.sin(2 * np.pi * f_wood * t) * np.exp(-t * 62.0)
        ) * amp * 0.48
        y[i0 : i0 + n] += hit.astype(np.float32)
    return y


def synth_paper_rustle(sr: int = SR, dur: float = 0.28) -> np.ndarray:
    rng = np.random.default_rng(101)
    n = int(sr * dur)
    t = np.arange(n, dtype=np.float64) / sr
    noise = rng.normal(0.0, 1.0, size=n)
    sos = signal.butter(3, [1400.0, 6500.0], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfilt(sos, noise)
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.3
    return (y * env * 0.16).astype(np.float32)


def synth_coastal_ambience(total_s: float, cut_to_cold_s: float, sr: int = SR) -> np.ndarray:
    rng = np.random.default_rng(77)
    n = int(round(total_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    wn_l = rng.normal(0.0, 1.0, size=n)
    wn_r = rng.normal(0.0, 1.0, size=n)
    # Warm ocean surf (soft low-mid)
    sos_surf = signal.butter(2, [90.0, 750.0], btype="bandpass", fs=sr, output="sos")
    surf_l = signal.sosfilt(sos_surf, wn_l)
    surf_r = signal.sosfilt(sos_surf, wn_r)
    swell = 0.65 + 0.35 * np.sin(2 * np.pi * 0.14 * t + 0.4)
    # Cold hollow coastal wind for heartbreak half
    sos_wind = signal.butter(3, [55.0, 320.0], btype="bandpass", fs=sr, output="sos")
    wind_l = signal.sosfilt(sos_wind, wn_r)
    wind_r = signal.sosfilt(sos_wind, wn_l)

    cold_mask = np.clip((t - cut_to_cold_s) / 0.35, 0.0, 1.0)
    warm_mask = 1.0 - cold_mask * 0.55

    out = np.zeros((n, 2), dtype=np.float32)
    out[:, 0] = (surf_l * swell * 0.032 * warm_mask + wind_l * 0.042 * cold_mask).astype(np.float32)
    out[:, 1] = (surf_r * swell * 0.032 * warm_mask + wind_r * 0.042 * cold_mask).astype(np.float32)
    return out


def synth_music_score(total_s: float, b04_start: float, b06_start: float, rehook_start: float, sr: int = SR) -> np.ndarray:
    """
    Warm coastal nylon-guitar + soft Rhodes (0..b04_start)
    -> CLEAN DEAD_SILENCE at b04_start (150ms natural decay, ZERO record-scratch!)
    -> Quiet solo cello sustain during Peredaan (b06_start..rehook_start)
    -> Rising tense minor cello + subtle pulse during Re-Hook (rehook_start..total_s)
    """
    n = int(round(total_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    out = np.zeros((n, 2), dtype=np.float64)

    # 1. Warm Acoustic Nylon Guitar Arpeggio + Soft Rhodes Pad (0.0 -> b04_start)
    # Chords: Cmaj7 -> Am7 -> Fmaj7 -> G6 (each ~2.8s)
    chords = [
        [261.63, 329.63, 392.00, 493.88, 659.25],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00, 523.25],  # Am7
        [174.61, 220.00, 261.63, 329.63, 440.00],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63, 493.88],  # G6
    ]
    step = 0.34
    cur = 0.05
    idx = 0
    while cur < b04_start - 0.12:
        chord = chords[(idx // 8) % len(chords)]
        note_f = chord[idx % len(chord)]
        dur = min(1.35, (b04_start + 0.15) - cur)
        if dur > 0.05:
            i0 = int(cur * sr)
            nn = min(int(dur * sr), n - i0)
            tt = np.arange(nn, dtype=np.float64) / sr
            # Plucked nylon timbre (fundamental + warm 2nd + soft 3rd harmonic)
            env = np.minimum(tt / 0.009, 1.0) * np.exp(-tt * 3.1)
            pluck = (
                0.68 * np.sin(2 * np.pi * note_f * tt)
                + 0.24 * np.sin(2 * np.pi * note_f * 2.0 * tt) * np.exp(-tt * 4.5)
                + 0.08 * np.sin(2 * np.pi * note_f * 3.0 * tt) * np.exp(-tt * 7.0)
            ) * env * 0.095
            pan = -0.25 if (idx % 2 == 0) else 0.25
            out[i0 : i0 + nn, 0] += pluck * (1.0 - 0.3 * pan)
            out[i0 : i0 + nn, 1] += pluck * (1.0 + 0.3 * pan)
        cur += step
        idx += 1

    # Soft Rhodes warm pad underneath Act 1
    warm_n = min(int((b04_start + 0.16) * sr), n)
    tw = t[:warm_n]
    pad = (
        0.45 * np.sin(2 * np.pi * 130.81 * tw)
        + 0.32 * np.sin(2 * np.pi * 196.00 * tw)
        + 0.23 * np.sin(2 * np.pi * 246.94 * tw)
    ) * (0.042 * np.minimum(tw / 0.8, 1.0))
    out[:warm_n, 0] += pad
    out[:warm_n, 1] += pad

    # Clean DEAD_SILENCE cut at b04_start (150ms smooth tail, zero click)
    cut_i = int(b04_start * sr)
    tail_n = int(0.15 * sr)
    if cut_i + tail_n < n:
        out[cut_i : cut_i + tail_n, :] *= np.linspace(1.0, 0.0, tail_n)[:, None]
        out[cut_i + tail_n :, :] = 0.0

    # 2. Peredaan solo cello (quiet A2 + E3 melancholic sustain) -> Rising Re-Hook Swell!
    c0 = int(b06_start * sr)
    if c0 < n:
        tc = t[c0:] - b06_start
        # Smooth vibrato solo cello harmonic texture
        vib = 1.0 + 0.0045 * np.sin(2 * np.pi * 4.8 * tc)
        f1 = 110.0 * vib  # A2
        f2 = 164.81 * vib  # E3
        f3 = 261.63 * vib  # C4 (minor third pathos)
        ph1 = 2 * np.pi * np.cumsum(f1) / sr
        ph2 = 2 * np.pi * np.cumsum(f2) / sr
        ph3 = 2 * np.pi * np.cumsum(f3) / sr
        cello = (
            0.52 * np.sin(ph1)
            + 0.26 * np.sin(2.0 * ph1)
            + 0.14 * np.sin(ph2)
            + 0.12 * np.sin(ph3)
        )
        # Low-pass warm bow filter
        sos_lp = signal.butter(2, 900.0, btype="lowpass", fs=sr, output="sos")
        cello = signal.sosfilt(sos_lp, cello)

        # Envelope: gentle quiet bed during Peredaan, rising tension swell in Re-Hook!
        rehook_rel = max(0.5, rehook_start - b06_start)
        per_env = np.minimum(tc / 0.8, 1.0) * 0.055
        swell_t = np.clip((tc - rehook_rel) / max(0.5, (total_s - rehook_start)), 0.0, 1.0)
        rehook_env = (swell_t ** 1.6) * 0.14
        # Crisp ending fade 80ms before frame end
        end_fade = np.clip((total_s - t[c0:]) / 0.08, 0.0, 1.0)
        total_env = (per_env + rehook_env) * end_fade

        # Subtle rising suspense heartbeat pulse during Re-Hook
        pulse = np.zeros_like(tc)
        for pt in [rehook_start + 0.05, rehook_start + 0.85, rehook_start + 1.55, rehook_start + 2.15]:
            if pt < total_s - 0.15:
                dt = t[c0:] - pt
                m = (dt >= 0.0) & (dt < 0.25)
                pulse[m] += np.sin(2 * np.pi * 56.0 * dt[m]) * np.exp(-dt[m] * 14.0) * 0.24

        out[c0:, 0] += cello * total_env + pulse * 0.85
        out[c0:, 1] += cello * total_env * 1.04 + pulse * 0.85

    return out.astype(np.float32)


def main():
    lines = synth_all_voices()

    # Build chronological, non-overlapping cinema timeline directly from measured WAV durations!
    # Target ~30.0s total (within 29.8 - 31.8s natural breathing range).
    cur = 0.28
    events = []

    def add_line(lid: str, pre_gap: float, pan: float = 0.0):
        nonlocal cur
        cur += pre_gap
        item = lines[lid]
        start = round(cur, 3)
        end = round(cur + item["duration"], 3)
        cur = end
        ev = {
            "id": lid,
            "speaker": item["speaker"],
            "start": start,
            "end": end,
            "duration": item["duration"],
            "pan": pan,
            "sub_display": item["sub_display"],
            "fx": item["fx"],
        }
        events.append(ev)
        return ev

    # B01: Hook (Kiosk golden morning, stopwatch + copper plate)
    b01_start = 0.0
    e1 = add_line("L01_Sari_Hook", 0.0, pan=-0.12)
    b01_end = round(e1["end"] + 0.25, 3)

    # B02: Warmth + Question (Bima grins, pats chest envelope, gentle bus warning)
    b02_start = b01_end
    cur = b02_start
    e2 = add_line("L02_Bima_Bet", 0.14, pan=0.14)
    b02_end = round(e2["end"] + 0.24, 3)

    # B03: Escalation (Plate 2 clicks + water surge -> Pier bench countdown 01:12..03:59)
    b03_start = b02_end
    plate_click1_t = round(b03_start + 0.30, 3)
    plate_click2_t = round(plate_click1_t + 0.18, 3)
    water_surge_t = round(plate_click2_t + 0.06, 3)
    bench_cut_t = round(water_surge_t + 0.88, 3)
    cur = bench_cut_t
    e3 = add_line("L03_Sari_VO", 0.12, pan=-0.06)
    b03_end = round(e3["end"] + 0.32, 3)

    # B04: Climax Part 1 (04:01 RED + DEAD SILENCE + Cold 7:1 Rembrandt + "Permisi... Mbak Sari, ya?")
    b04_start = b03_end
    cur = b04_start
    e4 = add_line("L04_Bima_Stranger", 0.55, pan=0.18)
    e5 = add_line("L05_Sari_Pen", 0.22, pan=-0.16)
    b04_end = round(e5["end"] + 0.28, 3)

    # B05: Climax Part 2 (Foreground smartphone + Hitchcock Dolly Zoom + Memo + "Emang kita pacaran?")
    b05_start = b04_end
    phone_tap_t = round(b05_start + 0.28, 3)
    cur = round(phone_tap_t + 0.18, 3)
    e6 = add_line("L06_Bima_Memo", 0.0, pan=0.22)
    sub_drop_t = round(e6["end"] - 0.85, 3)
    e7 = add_line("L07_Bima_Confused", 0.42, pan=0.16)
    b05_end = round(e7["end"] + 0.22, 3)

    # B06: Peredaan exhale (Pen drops + Sari quiet heartbreak whisper) -> Rising Re-Hook (Envelope clue!)
    b06_start = b05_end
    pen_drop_t = round(b06_start + 0.12, 3)
    cur = round(b06_start + 0.45, 3)
    e8 = add_line("L08_Sari_Heartbreak", 0.0, pan=-0.05)
    rehook_start = round(e8["end"] + 0.22, 3)
    total_s = round(rehook_start + 2.65, 3)

    print(f"[TIMELINE] Total duration = {total_s:.3f}s (beats: B01 0..{b01_end}, B02 ..{b02_end}, B03 ..{b03_end} [bench@{bench_cut_t}], B04 ..{b04_end}, B05 ..{b05_end}, B06 ..{rehook_start}..{total_s})")

    n_samples = int(round(total_s * SR))
    dialogue_bus = np.zeros((n_samples, 2), dtype=np.float32)
    sfx_bus = np.zeros((n_samples, 2), dtype=np.float32)

    # Place all dialogue clips
    for ev in events:
        place_stereo(dialogue_bus, lines[ev["id"]]["wav"], ev["start"], gain=1.0, pan=ev["pan"])

    # Place Foley SFX
    # B01 subtle stopwatch tick
    place_stereo(sfx_bus, synth_tick(SR, hi=True), 1.45, gain=0.65, pan=-0.2)
    # B02 subtle envelope pocket pat
    place_stereo(sfx_bus, synth_paper_rustle(SR, 0.18), b02_start + 1.85, gain=0.45, pan=0.2)
    # B03 copper plate 2 crisp metallic clicks + water surge + ticking countdown
    place_stereo(sfx_bus, synth_metal_click(SR, 2150.0), plate_click1_t, gain=0.92, pan=0.05)
    place_stereo(sfx_bus, synth_metal_click(SR, 2420.0), plate_click2_t, gain=0.96, pan=0.05)
    place_stereo(sfx_bus, synth_water_surge(SR, 1.05), water_surge_t, gain=0.82, pan=0.0)
    # Stopwatch ticking on bench speeding gently into 03:59
    tt_tick = bench_cut_t + 0.10
    tick_i = 0
    while tt_tick < b04_start - 0.12:
        place_stereo(sfx_bus, synth_tick(SR, hi=(tick_i % 2 == 0)), tt_tick, gain=0.52, pan=-0.12)
        prog = (tt_tick - bench_cut_t) / max(0.5, b04_start - bench_cut_t)
        tt_tick += 0.46 - 0.16 * prog
        tick_i += 1
    # B04 crimson 04:01 muted chime (clean tension, NO record scratch!)
    place_stereo(sfx_bus, synth_red_chime(SR), b04_start, gain=0.72, pan=0.0)
    # B04 dry gravel step + photo flip
    place_stereo(sfx_bus, synth_paper_rustle(SR, 0.22), b04_start + 0.35, gain=0.48, pan=0.25)
    # B05 smartphone tap + deep muted chest SUB_DROP on "kita putus, ya"
    place_stereo(sfx_bus, synth_tick(SR, hi=True), phone_tap_t, gain=0.80, pan=0.28)
    place_stereo(sfx_bus, synth_sub_drop(SR, 1.3), sub_drop_t, gain=0.88, pan=0.0)
    # B06 pen drop during Peredaan + envelope rustle on Re-Hook
    place_stereo(sfx_bus, synth_pen_drop(SR), pen_drop_t, gain=0.88, pan=-0.08)
    place_stereo(sfx_bus, synth_paper_rustle(SR, 0.30), rehook_start + 0.12, gain=0.72, pan=0.10)

    # Ambience + Music
    amb_bus = synth_coastal_ambience(total_s, b04_start, SR)
    music_bus = synth_music_score(total_s, b04_start, b06_start, rehook_start, SR)

    # Smooth sidechain ducking on music wherever dialogue is active
    env_mono = np.abs(dialogue_bus[:, 0]) + np.abs(dialogue_bus[:, 1])
    win = int(SR * 0.16)
    kernel = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(env_mono, kernel, mode="same")
    duck_gain = np.where(smooth_env > 0.015, 0.56, 1.0).astype(np.float32)
    duck_gain = np.convolve(duck_gain, kernel, mode="same")
    music_ducked = music_bus * duck_gain[:, None]

    # Pre-master sum
    pre_master = dialogue_bus * 1.05 + sfx_bus * 0.86 + amb_bus * 0.92 + music_ducked * 0.92
    peak = float(np.max(np.abs(pre_master)))
    if peak > 0.92:
        pre_master *= 0.90 / peak

    pre_path = V3_AUDIO_DIR / "E01_v3_premaster.wav"
    master_path = V3_AUDIO_DIR / "E01_v3_master.wav"
    sf.write(str(V3_AUDIO_DIR / "E01_v3_dialogue.wav"), dialogue_bus, SR, subtype="PCM_16")
    sf.write(str(pre_path), pre_master, SR, subtype="PCM_16")

    # 2-pass ffmpeg loudnorm to -15.0 LUFS / -1.0 dBTP, stripping metadata
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run(
        [ffmpeg, "-y", "-i", str(pre_path), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    jstart = r1.stderr.rfind("{")
    jend = r1.stderr.rfind("}") + 1
    stats = json.loads(r1.stderr[jstart:jend])
    ln_filter = (
        f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={stats['input_i']}:"
        f"measured_TP={stats['input_tp']}:measured_LRA={stats['input_lra']}:"
        f"measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}:linear=true"
    )
    subprocess.run(
        [
            ffmpeg, "-y", "-i", str(pre_path),
            "-af", ln_filter,
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            "-map_metadata", "-1",
            str(master_path),
        ],
        capture_output=True, text=True, check=True,
    )
    pre_path.unlink(missing_ok=True)
    print(f"[MASTER] Saved -15.0 LUFS master -> {master_path}")

    # Export exact 30fps lip-sync CSV from real dialogue stems
    total_frames = int(round(total_s * FPS))
    sari_mono = np.zeros(n_samples, dtype=np.float32)
    bima_mono = np.zeros(n_samples, dtype=np.float32)
    memo_mono = np.zeros(n_samples, dtype=np.float32)
    for ev in events:
        w = lines[ev["id"]]["wav"]
        i0 = int(round(ev["start"] * SR))
        i1 = min(n_samples, i0 + len(w))
        if i1 > i0:
            if ev["speaker"] == "sari":
                sari_mono[i0:i1] += np.abs(w[: i1 - i0])
            elif ev["speaker"] == "bima":
                bima_mono[i0:i1] += np.abs(w[: i1 - i0])
            elif ev["speaker"] == "bima_memo":
                memo_mono[i0:i1] += np.abs(w[: i1 - i0])

    csv_path = V3_AUDIO_DIR / "E01_v3_lipsync_30fps.csv"
    rows = ["frame,time,sari_mouth,bima_mouth,phone_wave"]
    spf = SR / float(FPS)
    s_prev = b_prev = m_prev = 0.0
    for fr in range(total_frames):
        s0 = int(fr * spf)
        s1 = min(n_samples, int((fr + 1) * spf))
        sm = min(1.0, float(np.mean(sari_mono[s0:s1]) * 7.2)) if s1 > s0 else 0.0
        bm = min(1.0, float(np.mean(bima_mono[s0:s1]) * 7.2)) if s1 > s0 else 0.0
        mm = min(1.0, float(np.mean(memo_mono[s0:s1]) * 8.5)) if s1 > s0 else 0.0
        # Gentle smoothing for organic mouth flap
        s_prev = 0.55 * sm + 0.45 * s_prev
        b_prev = 0.55 * bm + 0.45 * b_prev
        m_prev = 0.60 * mm + 0.40 * m_prev
        rows.append(f"{fr},{fr/FPS:.4f},{s_prev:.3f},{b_prev:.3f},{m_prev:.3f}")
    csv_path.write_text("\n".join(rows) + "\n")

    timeline = {
        "fps": FPS,
        "sample_rate": SR,
        "total_duration": total_s,
        "total_frames": total_frames,
        "beats": {
            "b01_start": b01_start, "b01_end": b01_end,
            "b02_start": b02_start, "b02_end": b02_end,
            "b03_start": b03_start, "plate_click1": plate_click1_t, "plate_click2": plate_click2_t,
            "water_surge": water_surge_t, "bench_cut": bench_cut_t, "b03_end": b03_end,
            "b04_start": b04_start, "b04_end": b04_end,
            "b05_start": b05_start, "phone_tap": phone_tap_t, "sub_drop": sub_drop_t, "b05_end": b05_end,
            "b06_start": b06_start, "pen_drop": pen_drop_t, "rehook_start": rehook_start, "b06_end": total_s,
        },
        "lines": events,
    }
    tl_path = V3_AUDIO_DIR / "timeline_v3.json"
    tl_path.write_text(json.dumps(timeline, indent=2, ensure_ascii=False) + "\n")
    print(f"[EXPORT] Wrote {tl_path.name} & {csv_path.name} ({total_frames} frames @ {FPS}fps)")


if __name__ == "__main__":
    main()
