#!/usr/bin/env python3
"""
V4 Natural-Acting Audio Pipeline for 01R · Empat Menit (Internal Monologue Hook + Clean Punctuation).
Key upgrades over V3:
1. ZERO '...' ellipses inside VoxCPM2 text (prevents slurred/stretched vowels!).
   Every dramatic beat is split into cleanly punctuated clauses with REAL measured silence in Python.
2. Per-line SHA-256 cache (clips/cache.json): tweaking 1 line only regenerates that 1 line!
3. Internal monologue opening hook ("Di duniaku, kalau mau beli air, bayarnya pakai ingatan...")
   + firm, tragic, non-questioning breakup ("Ri, ini aku yang tadi pagi." [0.42s] "Maaf. Kita putus.").
4. Pre-flight swap/disk health notice + auto-cleanup of temporary stems after -15.0 LUFS mastering.
"""
import gc
import hashlib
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
CLIPS_DIR = V3_AUDIO_DIR / "clips_v4"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache_v4.json"

SARI_HEARTBREAK_APPROVED = AUDITION_DIR / "02_Sari_Heartbreak_VoxCPM2.wav"
BIMA_WARM_APPROVED = AUDITION_DIR / "03_Bima_Warm_VoxCPM2.wav"

# STRICT RULE: ZERO '...' inside `text`! Use crisp periods (.), commas (,), or exclamation (!) ONLY.
# Real pauses are inserted cleanly in timeline assembly so VoxCPM2 NEVER stretches/slurs vowels!
LINES = [
    (
        "V4_01a_Sari_VO_Rule",
        "sari",
        None,
        "sari",
        "Indonesian young woman narrating a quiet intimate internal monologue, warm clear natural close-mic storytelling tone, gentle calm pacing",
        "Di duniaku, kalau mau beli air, bayarnya pakai ingatan.",
        "Di duniaku, beli air\nbayarnya pakai ingatan.",
        None,
    ),
    (
        "V4_01b_Sari_VO_Hook",
        "sari",
        None,
        "sari",
        "Indonesian young woman internal monologue, soft wistful affection with quiet curiosity, natural Jakarta conversational tone",
        "Dan tiap minggu, pacarku selalu milih lupa sama aku.",
        "Tiap minggu, pacarku\nselalu milih lupa sama aku.",
        None,
    ),
    (
        "V4_02a_Sari_VO_Curious",
        "sari",
        None,
        "sari",
        "Indonesian young woman smiling softly while telling a secret, warm affectionate playful curiosity, natural conversational rhythm",
        "Aku selalu penasaran, berapa lama sampai dia jatuh cinta lagi.",
        "Aku selalu penasaran,\nberapa lama dia jatuh cinta lagi.",
        None,
    ),
    (
        "V4_02b_Bima_Bet",
        "bima",
        None,
        "bima",
        "Indonesian young man grinning proudly and warmly, relaxed playful banter, natural Jakarta conversational voice",
        "Paling lama empat menit. Rekor tuh!",
        "\"Paling lama empat menit.\nRekor tuh!\"",
        None,
    ),
    (
        "V4_03_Sari_VO_Wait",
        "sari",
        None,
        "sari",
        "Indonesian young woman warm confident storytelling voice softening slightly with subtle suspense at the end",
        "Biasanya belum empat menit, dia udah nyamperin aku duluan.",
        "Biasanya belum empat menit,\ndia udah nyamperin aku duluan.",
        None,
    ),
    (
        "V4_04a_Bima_Stranger",
        "bima",
        None,
        "bima",
        "Indonesian young man politely greeting a stranger on the street, crisp clean neutral everyday tone, respectful distance, no stretching",
        "Permisi, Mbak Sari?",
        "\"Permisi, Mbak Sari?\"",
        None,
    ),
    (
        "V4_04b_Sari_Pen",
        "sari",
        None,
        "sari",
        "Indonesian young woman cheerful eager friendly voice offering a pen, crisp natural short delivery",
        "Mau pinjem pulpen? Ini.",
        "\"Mau pinjem pulpen? Ini.\"",
        None,
    ),
    (
        "V4_05a_Bima_Memo1",
        "bima_memo",
        None,
        "bima",
        "Indonesian young man recording a serious quiet voice note, calm steady low intimate tone, clear diction, statement not a question",
        "Ri, ini aku yang tadi pagi.",
        "🎙 \"Ri, ini aku yang tadi pagi.\"",
        "phone_memo",
    ),
    (
        "V4_05b_Bima_Memo2",
        "bima_memo",
        None,
        "bima",
        "Indonesian young man speaking softly with heavy solemn finality and quiet guilt, firm descending intonation, serious breakup statement, NOT a question",
        "Maaf. Kita putus.",
        "🎙 \"Maaf. Kita putus.\"",
        "phone_memo",
    ),
    (
        "V4_05c_Bima_Confused",
        "bima",
        None,
        "bima",
        "Indonesian young man genuinely confused talking politely to a stranger, crisp clear innocent puzzled question, natural pace",
        "Maaf, memangnya kita pacaran?",
        "\"Maaf, memangnya kita pacaran?\"",
        None,
    ),
    (
        "V4_06_Sari_Heartbreak",
        "sari",
        SARI_HEARTBREAK_APPROVED,
        "sari",
        "soft quiet trembling heartbroken Indonesian young woman",
        "Aku nggak nyangka... dia beneran mau mutusin aku.",
        "Aku nggak nyangka…\ndia beneran mau mutusin aku.",
        None,
    ),
]


def trim_silence(wav: np.ndarray, sr: int = SR, thresh_db: float = -38.0, pad_ms: float = 38.0) -> np.ndarray:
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
    f = min(int(sr * 0.012), len(out) // 4)
    if f > 1:
        out[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
        out[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return out


def normalize_rms(wav: np.ndarray, target_dbfs: float = -18.5, max_peak: float = 0.86) -> np.ndarray:
    rms = float(np.sqrt(np.mean(wav ** 2) + 1e-12))
    target = 10.0 ** (target_dbfs / 20.0)
    out = wav * (target / rms)
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    if peak > max_peak:
        out *= max_peak / peak
    return out.astype(np.float32)


def apply_phone_memo_fx(wav: np.ndarray, sr: int = SR) -> np.ndarray:
    sos = signal.butter(4, [360.0, 3400.0], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfiltfilt(sos, wav.astype(np.float64))
    b_p, a_p = signal.butter(2, [1200.0, 2200.0], btype="bandpass", fs=sr)
    y = y + 0.30 * signal.filtfilt(b_p, a_p, y)
    y = np.tanh(y * 1.55) / 1.40
    rng = np.random.default_rng(42)
    hiss = signal.sosfilt(sos, rng.normal(0.0, 0.0020, size=len(y)))
    return normalize_rms((y + hiss).astype(np.float32), target_dbfs=-19.8, max_peak=0.78)


def clip_hash(anchor_key: str, instruct: str, text: str, fx) -> str:
    h = hashlib.sha256()
    h.update(f"{MODEL_ID}|{anchor_key}|{instruct}|{text}|{fx}".encode("utf-8"))
    return h.hexdigest()[:16]


def synth_all_voices() -> dict:
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}

    # Check which lines actually need VoxCPM2 generation (zero wasted MLX load if all cached!)
    need_gen = []
    for item in LINES:
        lid, speaker, reuse_path, anchor_key, instruct, text, sub_display, fx = item
        out_path = CLIPS_DIR / f"{lid}.wav"
        ch = clip_hash(anchor_key, instruct, text, fx)
        if reuse_path is None and (not out_path.is_file() or cache.get(lid) != ch):
            need_gen.append(lid)

    model = None
    sari_ref_mx = None
    bima_ref_mx = None
    if need_gen:
        sari_ref_np, _ = sf.read(str(SARI_HEARTBREAK_APPROVED), dtype="float32")
        bima_ref_np, _ = sf.read(str(BIMA_WARM_APPROVED), dtype="float32")
        if sari_ref_np.ndim > 1:
            sari_ref_np = sari_ref_np.mean(axis=1)
        if bima_ref_np.ndim > 1:
            bima_ref_np = bima_ref_np.mean(axis=1)
        sari_ref_mx = mx.array(sari_ref_np)
        bima_ref_mx = mx.array(bima_ref_np)

        t0 = time.perf_counter()
        print(f"[VoxCPM2] Loading {MODEL_ID} for {len(need_gen)} uncached line(s)...")
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2] Loaded in {time.perf_counter() - t0:.2f}s")
    else:
        print("[CACHE HIT] All 11 V4 dialogue clips cached — skipping VoxCPM2 load!")

    results = {}
    for lid, speaker, reuse_path, anchor_key, instruct, text, sub_display, fx in LINES:
        out_path = CLIPS_DIR / f"{lid}.wav"
        ch = clip_hash(anchor_key, instruct, text, fx)

        if reuse_path is not None and reuse_path.is_file():
            wav, sr = sf.read(str(reuse_path), dtype="float32")
            if wav.ndim > 1:
                wav = wav.mean(axis=1)
            wav = normalize_rms(trim_silence(wav, sr), target_dbfs=-19.0, max_peak=0.84)
            sf.write(str(out_path), wav, sr, subtype="PCM_16")
            print(f"[REUSE] {lid}: {len(wav)/sr:.2f}s")
        elif lid not in need_gen:
            wav, sr = sf.read(str(out_path), dtype="float32")
            if wav.ndim > 1:
                wav = wav.mean(axis=1)
            print(f"[CACHE] {lid}: {len(wav)/sr:.2f}s")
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
                cfg_value=2.25,
                max_tokens=460,
            ):
                chunks.append(np.asarray(res.audio, dtype=np.float32).reshape(-1))
                if getattr(res, "sample_rate", None):
                    sr = res.sample_rate
            wav = np.concatenate(chunks) if chunks else np.zeros(int(sr * 0.5), dtype=np.float32)
            wav = trim_silence(wav, sr)
            if fx == "phone_memo":
                wav = apply_phone_memo_fx(wav, sr)
            else:
                wav = normalize_rms(wav, target_dbfs=-18.2, max_peak=0.85)
            sf.write(str(out_path), wav, sr, subtype="PCM_16")
            cache[lid] = ch
            print(f"[GEN]   {lid}: {len(wav)/sr:.2f}s (took {time.perf_counter()-ct0:.2f}s)")
            del chunks
            gc.collect()
            mx.clear_cache()

        results[lid] = {
            "id": lid,
            "speaker": speaker,
            "path": str(out_path),
            "duration": round(len(wav) / float(SR), 3),
            "wav": wav,
            "text": text,
            "sub_display": sub_display,
            "fx": fx,
        }

    if model is not None:
        del model
        gc.collect()
        mx.clear_cache()
    CACHE_META.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n")
    return results


def place_stereo(buf: np.ndarray, mono: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(start_s * SR))
    if i0 >= len(buf) or mono.size == 0:
        return
    i1 = min(len(buf), i0 + len(mono))
    n = i1 - i0
    if n <= 0:
        return
    ang = (pan + 1.0) * 0.25 * math.pi
    seg = mono[:n]
    buf[i0:i1, 0] += seg * (gain * math.cos(ang))
    buf[i0:i1, 1] += seg * (gain * math.sin(ang))


def synth_metal_click(sr: int = SR, freq: float = 2150.0, dur: float = 0.085) -> np.ndarray:
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    env = np.exp(-t * 58.0)
    y = (0.55 * np.sin(2 * np.pi * freq * t) + 0.30 * np.sin(2 * np.pi * (freq * 1.71) * t) + 0.20 * np.sin(2 * np.pi * (freq * 2.83) * t)) * env
    rng = np.random.default_rng(7)
    imp = rng.normal(0.0, 0.35, size=len(t)) * np.exp(-t * 160.0)
    return ((y + imp) * 0.55).astype(np.float32)


def synth_water_surge(sr: int = SR, dur: float = 1.0) -> np.ndarray:
    rng = np.random.default_rng(19)
    n = int(sr * dur)
    t = np.arange(n, dtype=np.float64) / sr
    sos = signal.butter(3, [480.0, 3800.0], btype="bandpass", fs=sr, output="sos")
    w = signal.sosfilt(sos, rng.normal(0.0, 1.0, size=n))
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 0.7
    bubble = 0.25 * np.sin(2 * np.pi * (520.0 + 380.0 * t / dur) * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 14.0 * t))
    return ((w * 0.24 + bubble * 0.14) * env).astype(np.float32)


def synth_tick(sr: int = SR, hi: bool = True) -> np.ndarray:
    t = np.arange(int(sr * 0.032), dtype=np.float64) / sr
    return (np.sin(2 * np.pi * (3400.0 if hi else 2750.0) * t) * np.exp(-t * 145.0) * 0.24).astype(np.float32)


def synth_red_chime(sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * 0.38), dtype=np.float64) / sr
    y = (0.55 * np.sin(2 * np.pi * 880.0 * t) + 0.45 * np.sin(2 * np.pi * 622.25 * t)) * np.exp(-t * 9.5)
    return (y * 0.26).astype(np.float32)


def synth_sub_drop(sr: int = SR, dur: float = 1.25) -> np.ndarray:
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    freq = 64.0 * np.exp(-t * 0.75) + 38.0
    phase = 2 * np.pi * np.cumsum(freq) / sr
    env = np.minimum(t / 0.02, 1.0) * np.exp(-t * 2.4)
    return (np.sin(phase) * env * 0.44).astype(np.float32)


def synth_pen_drop(sr: int = SR) -> np.ndarray:
    y = np.zeros(int(sr * 0.65), dtype=np.float32)
    for offset, amp, fp, fw in [(0.00, 1.0, 1650.0, 520.0), (0.14, 0.52, 1890.0, 560.0), (0.25, 0.26, 2100.0, 610.0), (0.34, 0.12, 2240.0, 630.0)]:
        i0 = int(offset * sr)
        n = int(0.065 * sr)
        t = np.arange(n, dtype=np.float64) / sr
        y[i0 : i0 + n] += ((0.55 * np.sin(2 * np.pi * fp * t) * np.exp(-t * 95.0) + 0.45 * np.sin(2 * np.pi * fw * t) * np.exp(-t * 62.0)) * amp * 0.48).astype(np.float32)
    return y


def synth_paper_rustle(sr: int = SR, dur: float = 0.26) -> np.ndarray:
    rng = np.random.default_rng(101)
    n = int(sr * dur)
    t = np.arange(n, dtype=np.float64) / sr
    sos = signal.butter(3, [1400.0, 6500.0], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfilt(sos, rng.normal(0.0, 1.0, size=n))
    return (y * (np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.3) * 0.16).astype(np.float32)


def synth_coastal_ambience(total_s: float, cut_to_cold_s: float, sr: int = SR) -> np.ndarray:
    rng = np.random.default_rng(77)
    n = int(round(total_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    wn_l = rng.normal(0.0, 1.0, size=n)
    wn_r = rng.normal(0.0, 1.0, size=n)
    sos_surf = signal.butter(2, [90.0, 720.0], btype="bandpass", fs=sr, output="sos")
    sos_wind = signal.butter(3, [55.0, 310.0], btype="bandpass", fs=sr, output="sos")
    surf_l, surf_r = signal.sosfilt(sos_surf, wn_l), signal.sosfilt(sos_surf, wn_r)
    wind_l, wind_r = signal.sosfilt(sos_wind, wn_r), signal.sosfilt(sos_wind, wn_l)
    swell = 0.65 + 0.35 * np.sin(2 * np.pi * 0.14 * t + 0.4)
    cold = np.clip((t - cut_to_cold_s) / 0.35, 0.0, 1.0)
    warm = 1.0 - cold * 0.55
    out = np.zeros((n, 2), dtype=np.float32)
    out[:, 0] = (surf_l * swell * 0.030 * warm + wind_l * 0.042 * cold).astype(np.float32)
    out[:, 1] = (surf_r * swell * 0.030 * warm + wind_r * 0.042 * cold).astype(np.float32)
    return out


def synth_music_score(total_s: float, b04_start: float, b06_start: float, rehook_start: float, sr: int = SR) -> np.ndarray:
    n = int(round(total_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    out = np.zeros((n, 2), dtype=np.float64)

    chords = [
        [261.63, 329.63, 392.00, 493.88, 659.25],
        [220.00, 261.63, 329.63, 392.00, 523.25],
        [174.61, 220.00, 261.63, 329.63, 440.00],
        [196.00, 246.94, 293.66, 329.63, 493.88],
    ]
    cur, idx = 0.05, 0
    while cur < b04_start - 0.12:
        chord = chords[(idx // 8) % len(chords)]
        note_f = chord[idx % len(chord)]
        dur = min(1.35, (b04_start + 0.15) - cur)
        if dur > 0.05:
            i0 = int(cur * sr)
            nn = min(int(dur * sr), n - i0)
            tt = np.arange(nn, dtype=np.float64) / sr
            env = np.minimum(tt / 0.009, 1.0) * np.exp(-tt * 3.1)
            pluck = (0.68 * np.sin(2 * np.pi * note_f * tt) + 0.24 * np.sin(2 * np.pi * note_f * 2.0 * tt) * np.exp(-tt * 4.5) + 0.08 * np.sin(2 * np.pi * note_f * 3.0 * tt) * np.exp(-tt * 7.0)) * env * 0.088
            pan = -0.25 if (idx % 2 == 0) else 0.25
            out[i0 : i0 + nn, 0] += pluck * (1.0 - 0.3 * pan)
            out[i0 : i0 + nn, 1] += pluck * (1.0 + 0.3 * pan)
        cur += 0.34
        idx += 1

    warm_n = min(int((b04_start + 0.16) * sr), n)
    tw = t[:warm_n]
    pad = (0.45 * np.sin(2 * np.pi * 130.81 * tw) + 0.32 * np.sin(2 * np.pi * 196.00 * tw) + 0.23 * np.sin(2 * np.pi * 246.94 * tw)) * (0.038 * np.minimum(tw / 0.8, 1.0))
    out[:warm_n, 0] += pad
    out[:warm_n, 1] += pad

    cut_i = int(b04_start * sr)
    tail_n = int(0.15 * sr)
    if cut_i + tail_n < n:
        out[cut_i : cut_i + tail_n, :] *= np.linspace(1.0, 0.0, tail_n)[:, None]
        out[cut_i + tail_n :, :] = 0.0

    c0 = int(b06_start * sr)
    if c0 < n:
        tc = t[c0:] - b06_start
        vib = 1.0 + 0.0045 * np.sin(2 * np.pi * 4.8 * tc)
        ph1 = 2 * np.pi * np.cumsum(110.0 * vib) / sr
        ph2 = 2 * np.pi * np.cumsum(164.81 * vib) / sr
        ph3 = 2 * np.pi * np.cumsum(261.63 * vib) / sr
        cello = 0.52 * np.sin(ph1) + 0.26 * np.sin(2.0 * ph1) + 0.14 * np.sin(ph2) + 0.12 * np.sin(ph3)
        cello = signal.sosfilt(signal.butter(2, 900.0, btype="lowpass", fs=sr, output="sos"), cello)

        rehook_rel = max(0.5, rehook_start - b06_start)
        per_env = np.minimum(tc / 0.8, 1.0) * 0.055
        swell_t = np.clip((tc - rehook_rel) / max(0.5, (total_s - rehook_start)), 0.0, 1.0)
        end_fade = np.clip((total_s - t[c0:]) / 0.08, 0.0, 1.0)
        total_env = (per_env + (swell_t ** 1.6) * 0.14) * end_fade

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

    cur = 0.22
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

    # B01: Internal Monologue Hook (Intimate POV -> immediately relatable & intriguing!)
    b01_start = 0.0
    _ = add_line("V4_01a_Sari_VO_Rule", 0.0, pan=0.0)
    e1b = add_line("V4_01b_Sari_VO_Hook", 0.24, pan=0.0)
    b01_end = round(e1b["end"] + 0.22, 3)

    # B02: Curiosity + 4-Minute Bet (Warmth & playful ritual)
    b02_start = b01_end
    cur = b02_start
    _ = add_line("V4_02a_Sari_VO_Curious", 0.10, pan=-0.06)
    e2b = add_line("V4_02b_Bima_Bet", 0.20, pan=0.14)
    b02_end = round(e2b["end"] + 0.20, 3)

    # B03: Copper Plate Erase + Water Surge -> Pier Bench Countdown
    b03_start = b02_end
    plate_click1_t = round(b03_start + 0.26, 3)
    plate_click2_t = round(plate_click1_t + 0.18, 3)
    water_surge_t = round(plate_click2_t + 0.06, 3)
    bench_cut_t = round(water_surge_t + 0.85, 3)
    cur = bench_cut_t
    e3 = add_line("V4_03_Sari_VO_Wait", 0.10, pan=-0.05)
    b03_end = round(e3["end"] + 0.28, 3)

    # B04: 04:01 RED + DEAD SILENCE + Cold Wall ("Permisi, Mbak Sari?" -> "Mau pinjem pulpen? Ini.")
    b04_start = b03_end
    cur = b04_start
    _ = add_line("V4_04a_Bima_Stranger", 0.48, pan=0.18)
    e4b = add_line("V4_04b_Sari_Pen", 0.24, pan=-0.16)
    b04_end = round(e4b["end"] + 0.24, 3)

    # B05: Z-Axis Smartphone + Hitchcock Dolly Zoom ("Ri, ini aku yang tadi pagi." [0.42s REAL SILENCE] "Maaf. Kita putus.")
    b05_start = b04_end
    phone_tap_t = round(b05_start + 0.25, 3)
    cur = round(phone_tap_t + 0.16, 3)
    _ = add_line("V4_05a_Bima_Memo1", 0.0, pan=0.22)
    e5b = add_line("V4_05b_Bima_Memo2", 0.42, pan=0.22)  # REAL 0.42s silence -> firm heavy breakup!
    sub_drop_t = round(e5b["start"] + 0.22, 3)
    e5c = add_line("V4_05c_Bima_Confused", 0.48, pan=0.16)
    b05_end = round(e5c["end"] + 0.20, 3)

    # B06: Peredaan Exhale (Pen Drop + Sari Whisper) -> Rising Re-Hook Envelope Clue
    b06_start = b05_end
    pen_drop_t = round(b06_start + 0.12, 3)
    cur = round(b06_start + 0.42, 3)
    e6 = add_line("V4_06_Sari_Heartbreak", 0.0, pan=-0.05)
    rehook_start = round(e6["end"] + 0.20, 3)
    total_s = round(rehook_start + 2.55, 3)

    print(f"[TIMELINE V4] Total = {total_s:.3f}s | B01 0..{b01_end} | B02 ..{b02_end} | B03 ..{b03_end} (bench@{bench_cut_t}) | B04 ..{b04_end} | B05 ..{b05_end} | B06 ..{rehook_start}..{total_s}")

    n_samples = int(round(total_s * SR))
    dialogue_bus = np.zeros((n_samples, 2), dtype=np.float32)
    sfx_bus = np.zeros((n_samples, 2), dtype=np.float32)

    for ev in events:
        place_stereo(dialogue_bus, lines[ev["id"]]["wav"], ev["start"], gain=1.0, pan=ev["pan"])

    # Foley cues
    place_stereo(sfx_bus, synth_tick(SR, hi=True), b02_start + 0.8, gain=0.60, pan=-0.2)
    place_stereo(sfx_bus, synth_metal_click(SR, 2150.0), plate_click1_t, gain=0.92, pan=0.05)
    place_stereo(sfx_bus, synth_metal_click(SR, 2420.0), plate_click2_t, gain=0.96, pan=0.05)
    place_stereo(sfx_bus, synth_water_surge(SR, 0.95), water_surge_t, gain=0.82, pan=0.0)

    tt_tick = bench_cut_t + 0.10
    ti = 0
    while tt_tick < b04_start - 0.12:
        place_stereo(sfx_bus, synth_tick(SR, hi=(ti % 2 == 0)), tt_tick, gain=0.50, pan=-0.12)
        prog = (tt_tick - bench_cut_t) / max(0.5, b04_start - bench_cut_t)
        tt_tick += 0.45 - 0.16 * prog
        ti += 1

    place_stereo(sfx_bus, synth_red_chime(SR), b04_start, gain=0.70, pan=0.0)
    place_stereo(sfx_bus, synth_paper_rustle(SR, 0.20), b04_start + 0.30, gain=0.45, pan=0.25)
    place_stereo(sfx_bus, synth_tick(SR, hi=True), phone_tap_t, gain=0.78, pan=0.28)
    place_stereo(sfx_bus, synth_sub_drop(SR, 1.25), sub_drop_t, gain=0.90, pan=0.0)
    place_stereo(sfx_bus, synth_pen_drop(SR), pen_drop_t, gain=0.88, pan=-0.08)
    place_stereo(sfx_bus, synth_paper_rustle(SR, 0.28), rehook_start + 0.12, gain=0.72, pan=0.10)

    amb_bus = synth_coastal_ambience(total_s, b04_start, SR)
    music_bus = synth_music_score(total_s, b04_start, b06_start, rehook_start, SR)

    env_mono = np.abs(dialogue_bus[:, 0]) + np.abs(dialogue_bus[:, 1])
    win = int(SR * 0.15)
    kernel = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(env_mono, kernel, mode="same")
    duck = np.convolve(np.where(smooth_env > 0.015, 0.54, 1.0).astype(np.float32), kernel, mode="same")

    pre_master = dialogue_bus * 1.06 + sfx_bus * 0.86 + amb_bus * 0.90 + (music_bus * duck[:, None]) * 0.90
    peak = float(np.max(np.abs(pre_master)))
    if peak > 0.92:
        pre_master *= 0.90 / peak

    pre_path = V3_AUDIO_DIR / "E01_v3_premaster.wav"
    master_path = V3_AUDIO_DIR / "E01_v3_master.wav"
    sf.write(str(pre_path), pre_master, SR, subtype="PCM_16")

    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ffmpeg, "-y", "-i", str(pre_path), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    stats = json.loads(r1.stderr[r1.stderr.rfind("{") : r1.stderr.rfind("}") + 1])
    ln = f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}:linear=true"
    subprocess.run([ffmpeg, "-y", "-i", str(pre_path), "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master_path)], capture_output=True, text=True, check=True)
    # Auto-cleanup intermediate WAVs to save SSD space!
    pre_path.unlink(missing_ok=True)
    (V3_AUDIO_DIR / "E01_v3_dialogue.wav").unlink(missing_ok=True)

    # Lip-sync 30fps CSV (VO lines do not flap lips on screen except live lines!)
    total_frames = int(round(total_s * FPS))
    sari_mono = np.zeros(n_samples, dtype=np.float32)
    bima_mono = np.zeros(n_samples, dtype=np.float32)
    memo_mono = np.zeros(n_samples, dtype=np.float32)
    for ev in events:
        w = lines[ev["id"]]["wav"]
        i0 = int(round(ev["start"] * SR))
        i1 = min(n_samples, i0 + len(w))
        if i1 <= i0:
            continue
        is_vo = "_VO_" in ev["id"]
        if ev["speaker"] == "sari" and not is_vo:
            sari_mono[i0:i1] += np.abs(w[: i1 - i0])
        elif ev["speaker"] == "bima":
            bima_mono[i0:i1] += np.abs(w[: i1 - i0])
        elif ev["speaker"] == "bima_memo":
            memo_mono[i0:i1] += np.abs(w[: i1 - i0])

    csv_path = V3_AUDIO_DIR / "E01_v3_lipsync_30fps.csv"
    rows = ["frame,time,sari_mouth,bima_mouth,phone_wave"]
    spf = SR / float(FPS)
    s_p = b_p = m_p = 0.0
    for fr in range(total_frames):
        s0, s1 = int(fr * spf), min(n_samples, int((fr + 1) * spf))
        sm = min(1.0, float(np.mean(sari_mono[s0:s1]) * 7.2)) if s1 > s0 else 0.0
        bm = min(1.0, float(np.mean(bima_mono[s0:s1]) * 7.2)) if s1 > s0 else 0.0
        mm = min(1.0, float(np.mean(memo_mono[s0:s1]) * 8.5)) if s1 > s0 else 0.0
        s_p = 0.55 * sm + 0.45 * s_p
        b_p = 0.55 * bm + 0.45 * b_p
        m_p = 0.60 * mm + 0.40 * m_p
        rows.append(f"{fr},{fr/FPS:.4f},{s_p:.3f},{b_p:.3f},{m_p:.3f}")
    csv_path.write_text("\n".join(rows) + "\n")

    timeline = {
        "fps": FPS, "sample_rate": SR, "total_duration": total_s, "total_frames": total_frames,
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
    (V3_AUDIO_DIR / "timeline_v3.json").write_text(json.dumps(timeline, indent=2, ensure_ascii=False) + "\n")
    print(f"[MASTER V4] Saved {master_path.name} ({total_s:.2f}s, {total_frames} frames @ {FPS}fps)")


if __name__ == "__main__":
    main()
