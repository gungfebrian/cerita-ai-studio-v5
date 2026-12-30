#!/usr/bin/env python3
"""
Aura Video — Master Audio, Phonk/Bass-House Beat, Cinema SFX & VoxCPM2-4bit Generator
=====================================================================================
Project  : "Asep Lagi Tidur Siang" (Aura-Video / Cerita-AI)
Engine   : mlx-community/VoxCPM2-4bit (48 kHz native Indonesian, 5 brand-new voices)
Music    : 100% Original 126 BPM G#-Phrygian Aura Phonk / Electro-Bass House Synthesizer
           (Portamento distorted brass/reese lead, 808 sub, layered club kick,
            sidechain pump, 3 precision Silence-Drops, risers & sub-bass detonations)
SFX      : Reusable 48 kHz stereo procedural cinema stems saved under Assets/Audio/stems/
Master   : 48 kHz stereo, 2-pass ffmpeg loudnorm to -14.0 LUFS / -1.0 dBTP
Outputs  :
  - Aura_Asep_master.wav
  - timeline_aura.json (all exact beat timestamps + section & silence windows)
  - lipsync_aura.csv (24 fps primary) & lipsync_aura_30fps.csv (30 fps companion)
  - stems/aura_phonk_beat.wav
  - stems/sfx_sword_clang.wav
  - stems/sfx_beam_blast.wav
  - stems/sfx_galaxy_boom.wav
  - stems/sfx_flick_shockwave.wav

Rules Compliance (RULES-SUARA-VOXCPM2.md):
  - ZERO recycled voice anchors (5 brand-new anchors)
  - ZERO '...' ellipses in any TTS input (enforced by assertion)
  - Dynamic max_tokens to eliminate trailing hallucinations
  - Per-line SHA-256 cache (clips/cache.json)
"""

import argparse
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

# ---------------------------------------------------------------------------
# Paths & Audio Constants
# ---------------------------------------------------------------------------
SR = 48000
FPS_PRIMARY = 24
FPS_ALT = 30
BPM = 126.0
BEAT_SEC = 60.0 / BPM          # 0.476190... s
BAR_SEC = BEAT_SEC * 4.0       # 1.904761... s
STEP16_SEC = BEAT_SEC / 4.0    # 0.119047... s
MODEL_ID = "mlx-community/VoxCPM2-4bit"

ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video")
AUDIO_DIR = ROOT / "Assets" / "Audio"
STEMS_DIR = AUDIO_DIR / "stems"
CLIPS_DIR = AUDIO_DIR / "clips"
ANCHOR_DIR = AUDIO_DIR / "anchors"
CACHE_META = CLIPS_DIR / "cache.json"

for _d in (AUDIO_DIR, STEMS_DIR, CLIPS_DIR, ANCHOR_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 5 Brand-New Unique Indonesian VoxCPM2-4bit Voice Anchors (ZERO Reuse!)
# ---------------------------------------------------------------------------
VOICE_ANCHORS = {
    "narator": (
        "Indonesian charismatic energetic male storyteller age 27, crisp viral TikTok narrator voice, "
        "punchy dynamic diction, confident playful rhythm, broadcast clarity",
        "Selamat datang di desa paling santai sedunia, tempat orang biasa bisa bikin monster kabur ketakutan.",
    ),
    "asep": (
        "Indonesian young man age 21 ultra-chill sleepy ice-cold deadpan voice, low relaxed smooth baritone, "
        "completely unbothered flat effortless cadence, half-asleep supreme calm",
        "Santai aja. Gua cuma mau tidur siang sebentar di bawah pohon rindang ini.",
    ),
    "ujang": (
        "Indonesian young village sidekick male age 19, higher-pitched nimble nervous comedic voice, "
        "anxious fast urgent slightly breathless delivery, expressive friendly worry",
        "Waduh, gawat banget ini! Cepat kabur sebelum terjadi keributan besar di kampung.",
    ),
    "pendekar": (
        "Indonesian loud arrogant booming anime warrior male age 34, deep gravelly commanding chest voice, "
        "aggressive overconfident boastful roar, theatrical martial arts bravado",
        "Minggir semua! Tidak ada satu pun pendekar di negeri ini yang sanggup menahan kekuatanku!",
    ),
    "raksasa": (
        "Indonesian colossal apocalyptic ancient giant male age 46, ultra-deep rumbling slow bass voice, "
        "menacing slow resonant ominous pronunciation, heavy theatrical doom",
        "Langit akan runtuh dan bumi akan bergetar di hadapan kehancuran yang kubawa hari ini.",
    ),
}

# ---------------------------------------------------------------------------
# Dialogue Script (ZERO '...' ellipses — enforced strictly!)
# Tuple: (id, speaker, character, anchor_key, instruct, text, sub, fx)
# Note: speaker ending with '_vo' does NOT animate mouth in lipsync CSVs.
# ---------------------------------------------------------------------------
AURA_LINES = [
    # ACT 0 — HOOK
    (
        "A01_Narator_Hook1", "narator_vo", "narator", "narator",
        "Indonesian energetic charismatic male narrator age 27, punchy viral hook delivery, crisp urgent storytelling rhythm",
        "Di desa ini, lu nggak boleh bangunin Asep yang lagi tidur siang.",
        "Di desa ini, lu nggak boleh bangunin\nAsep yang lagi tidur siang.",
        "narrator",
    ),
    (
        "A02_Narator_Hook2", "narator_vo", "narator", "narator",
        "Indonesian energetic charismatic male narrator age 27, intriguing playful punchy storytelling beat with rising anticipation",
        "Hari ini, ada tiga yang nekat nyoba.",
        "Hari ini, ada tiga yang nekat nyoba.",
        "narrator",
    ),
    # ACT 1 — BOSS 1: PENDEKAR
    (
        "A03_Pendekar_Challenge", "pendekar", "pendekar", "pendekar",
        "Indonesian booming loud arrogant warrior male age 34, shouting fiercely and aggressively challenging an opponent",
        "Woi, bangun! Gua datang buat ngelawan lu!",
        "\"WOI, BANGUN!\nGua datang buat ngelawan lu!\"",
        "warrior",
    ),
    (
        "A04_Ujang_Warn", "ujang", "ujang", "ujang",
        "Indonesian nervous comic village guy age 19, hushed panicked pleading urgent warning, worried voice",
        "Bang, tolong. Jangan bangunin dia.",
        "\"Bang, tolong.\nJangan bangunin dia.\"",
        None,
    ),
    (
        "A05_Pendekar_Mock", "pendekar", "pendekar", "pendekar",
        "Indonesian loud arrogant warrior male age 34, cocky mocking sneering taunt with smug bravado",
        "Takut lu, bocil?",
        "\"Takut lu, bocil?\"",
        "warrior",
    ),
    (
        "A06_Ujang_Burn", "ujang", "ujang", "ujang",
        "Indonesian nervous comic village guy age 19, quick honest deadpan worried reply with comic timing",
        "Iya, takut buat abang.",
        "\"Iya, takut buat abang.\"",
        None,
    ),
    (
        "A07_Pendekar_Huh", "pendekar", "pendekar", "pendekar",
        "Indonesian warrior male age 34 suddenly shocked confused and speechless, crisp short stunned disbelief",
        "Lho, kok bisa?",
        "\"Lho, kok bisa?\"",
        None,
    ),
    (
        "A08_Asep_Line1", "asep", "asep", "asep",
        "Indonesian young man age 21 ultra-chill sleepy ice-cold deep deadpan voice, unbothered flat effortless dismissal, eyes still closed",
        "Bangunin gua kalau lu udah mulai.",
        "\"Bangunin gua kalau lu udah mulai.\"",
        "asep_cold",
    ),
    # ACT 2 — BOSS 2: METEOR
    (
        "A09_Narator_Boss2", "narator_vo", "narator", "narator",
        "Indonesian energetic charismatic male narrator age 27, hyped amazed storytelling delivery building into shock",
        "Dia bahkan belum buka mata. Terus, meteor jatuh dari langit.",
        "Dia bahkan belum buka mata.\nTerus, meteor jatuh dari langit.",
        "narrator",
    ),
    (
        "A10_Asep_Line2", "asep", "asep", "asep",
        "Indonesian young man age 21 ice-cold deep deadpan minimal effort voice, two chilling calm flat words",
        "Salah planet.",
        "\"Salah planet.\"",
        "asep_cold",
    ),
    # ACT 3 — BOSS 3: RAKSASA AKHIR DUNIA
    (
        "A11_Narator_Boss3a", "narator_vo", "narator", "narator",
        "Indonesian energetic male narrator age 27, impressed amused narration with crisp timing",
        "Buat meteor tadi, dia cuma buka satu mata.",
        "Buat meteor tadi,\ndia cuma buka satu mata.",
        "narrator",
    ),
    (
        "A12_Narator_Boss3b", "narator_vo", "narator", "narator",
        "Indonesian male narrator age 27 dropping into dramatic awe and tense suspense",
        "Tiba-tiba, sesuatu berdiri nutupin matahari.",
        "Tiba-tiba, sesuatu berdiri\nnutupin matahari.",
        "narrator",
    ),
    (
        "A13_Raksasa_Doom", "raksasa", "raksasa", "raksasa",
        "Indonesian colossal apocalyptic ancient giant male age 46, slow booming terrifying godly declaration of doom",
        "Aku adalah akhir dari dunia ini!",
        "\"AKU ADALAH AKHIR\nDARI DUNIA INI!\"",
        "titan",
    ),
    (
        "A14_Narator_Stand", "narator_vo", "narator", "narator",
        "Indonesian charismatic male narrator age 27, hushed hyped chills-inducing dramatic buildup",
        "Dan buat pertama kalinya hari ini, Asep berdiri.",
        "Dan buat pertama kalinya hari ini,\nAsep berdiri.",
        "narrator",
    ),
    (
        "A15_Asep_Line3", "asep", "asep", "asep",
        "Indonesian young man age 21 absolute-zero ice-cold deep calm deadpan voice, quiet terrifying effortless authority",
        "Lu ngehalangin cahaya gua.",
        "\"Lu ngehalangin cahaya gua.\"",
        "asep_cold",
    ),
    # ACT 4 — PAYOFF & SEAMLESS LOOP
    (
        "A16_Raksasa_Sorry", "raksasa", "raksasa", "raksasa",
        "Indonesian giant male age 46 now humbled polite awkward quiet apology, clear gentle Indonesian diction",
        "Maaf ya, Bang.",
        "\"Maaf ya, Bang.\"",
        "titan_sorry",
    ),
    (
        "A17_Ujang_Shush", "ujang", "ujang", "ujang",
        "Indonesian nervous comic village guy age 19 hushed urgent whisper warning everyone to stay quiet",
        "Jangan berisik!",
        "\"Ssttt! Jangan berisik!\"",
        None,
    ),
    (
        "A18_Narator_Loop", "narator_vo", "narator", "narator",
        "Indonesian energetic charismatic male narrator age 27, crisp punchy upbeat cliffhanger loop phrase",
        "Dan itulah kenapa,",
        "Dan itulah kenapa...",
        "narrator",
    ),
]


# ---------------------------------------------------------------------------
# Utility DSP & Voice Post-Processing Helpers
# ---------------------------------------------------------------------------
def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


def trim_sil(wav: np.ndarray, sr: int = SR, thresh_db: float = -38.0, pad_ms: float = 30.0) -> np.ndarray:
    if wav.size == 0:
        return wav.astype(np.float32)
    peak = max(float(np.max(np.abs(wav))), 1e-6)
    ab = np.where(np.abs(wav) > (10.0 ** (thresh_db / 20.0)) * peak)[0]
    if ab.size == 0:
        return wav.astype(np.float32)
    p = int(sr * pad_ms / 1000.0)
    out = wav[max(0, int(ab[0]) - p) : min(len(wav), int(ab[-1]) + p)].copy()
    f = min(int(sr * 0.008), len(out) // 4)
    if f > 1:
        out[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
        out[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return out.astype(np.float32)


def norm_rms(wav: np.ndarray, db: float = -16.5, pk: float = 0.88) -> np.ndarray:
    if wav.size == 0:
        return wav.astype(np.float32)
    rms = float(np.sqrt(np.mean(wav.astype(np.float64) ** 2) + 1e-12))
    out = wav.astype(np.float64) * ((10.0 ** (db / 20.0)) / rms)
    m = float(np.max(np.abs(out)))
    if m > pk:
        out *= pk / m
    return out.astype(np.float32)


def voice_presence_eq(wav: np.ndarray, sr: int = SR, hp_hz: float = 85.0, presence_boost: float = 0.25) -> np.ndarray:
    """Clean broadcast polish: remove sub mud + gentle upper-mid consonant clarity."""
    x = wav.astype(np.float64)
    sos_hp = signal.butter(2, hp_hz, btype="highpass", fs=sr, output="sos")
    x = signal.sosfilt(sos_hp, x)
    sos_mid = signal.butter(2, [2200.0, 5600.0], btype="bandpass", fs=sr, output="sos")
    x = x + signal.sosfilt(sos_mid, x) * presence_boost
    return x.astype(np.float32)


def make_cavern_ir(dur_s: float = 1.35, sr: int = SR, metallic: float = 0.45, seed: int = 77) -> np.ndarray:
    """Stereo metallic-cavern impulse response for colossal Titan acoustics."""
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(seed)
    ir = np.zeros((n, 2), dtype=np.float64)
    # Early metallic reflections
    early_ms = [17, 29, 43, 61, 83, 113, 149, 193]
    for idx, ms in enumerate(early_ms):
        pos = int(ms * sr / 1000.0)
        if pos < n:
            amp = 0.52 * (0.78 ** idx)
            ir[pos, idx % 2] += amp * (1.0 if idx % 3 else -1.0)
            if pos + 23 < n:
                ir[pos + 23, 1 - (idx % 2)] += amp * 0.65
    # Diffuse tail + resonant metallic sheen
    tail_l = rng.normal(0.0, 1.0, size=n) * np.exp(-t * (4.2 / dur_s))
    tail_r = rng.normal(0.0, 1.0, size=n) * np.exp(-t * (4.0 / dur_s))
    sos_dark = signal.butter(2, [140.0, 2600.0], btype="bandpass", fs=sr, output="sos")
    tail_l = signal.sosfilt(sos_dark, tail_l)
    tail_r = signal.sosfilt(sos_dark, tail_r)
    if metallic > 0.0:
        ring = (
            np.sin(2.0 * np.pi * 155.56 * t) * 0.35
            + np.sin(2.0 * np.pi * 233.08 * t) * 0.25
            + np.sin(2.0 * np.pi * 415.30 * t) * 0.15
        ) * np.exp(-t * 5.2) * metallic
        tail_l += ring
        tail_r -= ring * 0.85
    ir[:, 0] += tail_l * 0.22
    ir[:, 1] += tail_r * 0.22
    ir[0, :] = 1.0
    return ir


def apply_voice_fx(wav: np.ndarray, fx: str | None, sr: int = SR) -> np.ndarray:
    """Returns stereo (N, 2) or mono (N,) processed voice clip."""
    if fx == "narrator":
        y = voice_presence_eq(wav, sr, hp_hz=90.0, presence_boost=0.34)
        # Subtle punchy broadcast saturation
        y = np.tanh(y * 1.28) / 1.15
        return norm_rms(y, db=-15.5, pk=0.90)

    if fx == "asep_cold":
        # Close-mic silky deadpan with warm chest weight (minimal HP) + subtle icy clarity
        x = wav.astype(np.float64)
        sos_hp = signal.butter(2, 65.0, btype="highpass", fs=sr, output="sos")
        x = signal.sosfilt(sos_hp, x)
        sos_warm = signal.butter(2, [110.0, 260.0], btype="bandpass", fs=sr, output="sos")
        sos_air = signal.butter(2, [2800.0, 6200.0], btype="bandpass", fs=sr, output="sos")
        x = x + signal.sosfilt(sos_warm, x) * 0.28 + signal.sosfilt(sos_air, x) * 0.22
        return norm_rms(x.astype(np.float32), db=-16.2, pk=0.88)

    if fx == "warrior":
        y = voice_presence_eq(wav, sr, hp_hz=85.0, presence_boost=0.32)
        y = np.tanh(y * 1.45) / 1.22
        return norm_rms(y, db=-15.2, pk=0.90)

    if fx == "titan":
        # Colossal apocalyptic pitch-down (0.78x speed = ~-4.3 semitones organic formant shift)
        # + layered sub-octave growl + stereo metallic cavern reverb!
        x = wav.astype(np.float64)
        new_len = int(round(len(x) / 0.78))
        deep = signal.resample(x, new_len)
        # Sub-octave chest rumble (octave below via half-speed + lowpass 150 Hz)
        sub_raw = signal.resample(x, int(round(len(x) / 0.50)))[:new_len]
        if len(sub_raw) < new_len:
            sub_raw = np.pad(sub_raw, (0, new_len - len(sub_raw)))
        sos_sub = signal.butter(3, [40.0, 165.0], btype="bandpass", fs=sr, output="sos")
        sub_layer = signal.sosfilt(sos_sub, sub_raw) * 0.55
        dry = np.tanh((deep + sub_layer) * 1.65) * 0.72
        # Stereo metallic cavern reverb
        ir = make_cavern_ir(dur_s=1.45, sr=sr, metallic=0.45, seed=91)
        wet_l = signal.fftconvolve(dry, ir[:, 0], mode="full")
        wet_r = signal.fftconvolve(dry, ir[:, 1], mode="full")
        st = np.stack([wet_l, wet_r], axis=1)
        # Blend dry + wet (keep tail cleanly trimmed)
        pad_n = len(st) - len(dry)
        dry_pad = np.pad(dry, (0, pad_n))
        out = np.stack([dry_pad * 0.72 + st[:, 0] * 0.42, dry_pad * 0.72 + st[:, 1] * 0.42], axis=1)
        # Fade out tail smoothly to ~0.65s past speech end
        keep = min(len(out), new_len + int(0.65 * sr))
        out = out[:keep]
        fade = min(int(0.18 * sr), len(out) // 3)
        out[-fade:, :] *= np.linspace(1.0, 0.0, fade)[:, None]
        rms = float(np.sqrt(np.mean(out ** 2) + 1e-12))
        out *= (10.0 ** (-14.8 / 20.0)) / rms
        pk = float(np.max(np.abs(out)))
        if pk > 0.90:
            out *= 0.90 / pk
        return out.astype(np.float32)

    if fx == "titan_sorry":
        # Humbled, tiny embarrassed pitch-dropped distant sky echo!
        x = wav.astype(np.float64)
        new_len = int(round(len(x) / 0.88))
        y = signal.resample(x, new_len)
        sos_dist = signal.butter(2, [220.0, 3800.0], btype="bandpass", fs=sr, output="sos")
        y = signal.sosfilt(sos_dist, y)
        ir = make_cavern_ir(dur_s=1.05, sr=sr, metallic=0.12, seed=42)
        wl = signal.fftconvolve(y, ir[:, 0], mode="full")
        wr = signal.fftconvolve(y, ir[:, 1], mode="full")
        keep = min(len(wl), new_len + int(0.55 * sr))
        pad_n = keep - len(y)
        y_pad = np.pad(y, (0, max(0, pad_n)))[:keep]
        out = np.stack([y_pad * 0.62 + wl[:keep] * 0.45, y_pad * 0.62 + wr[:keep] * 0.45], axis=1)
        fade = min(int(0.15 * sr), len(out) // 3)
        out[-fade:, :] *= np.linspace(1.0, 0.0, fade)[:, None]
        rms = float(np.sqrt(np.mean(out ** 2) + 1e-12))
        out *= (10.0 ** (-19.2 / 20.0)) / rms
        pk = float(np.max(np.abs(out)))
        if pk > 0.82:
            out *= 0.82 / pk
        return out.astype(np.float32)

    # Default clean character voice (Ujang, stunned Pendekar)
    y = voice_presence_eq(wav, sr, hp_hz=95.0, presence_boost=0.25)
    return norm_rms(y, db=-16.5, pk=0.88)


def place_audio(buf: np.ndarray, clip: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0):
    """Mix mono or stereo clip into stereo master buffer at start_s."""
    i0 = int(round(start_s * SR))
    if i0 >= len(buf):
        return
    src_start = 0
    if i0 < 0:
        src_start = -i0
        i0 = 0
    n_avail = len(clip) - src_start
    if n_avail <= 0:
        return
    n_copy = min(len(buf) - i0, n_avail)
    if n_copy <= 0:
        return
    if clip.ndim == 1:
        ang = (pan + 1.0) * 0.25 * math.pi
        seg = clip[src_start : src_start + n_copy]
        buf[i0 : i0 + n_copy, 0] += seg * (gain * math.cos(ang))
        buf[i0 : i0 + n_copy, 1] += seg * (gain * math.sin(ang))
    else:
        seg = clip[src_start : src_start + n_copy, :2]
        buf[i0 : i0 + n_copy, 0] += seg[:, 0] * gain
        buf[i0 : i0 + n_copy, 1] += seg[:, 1] * gain


# ---------------------------------------------------------------------------
# Studio-Grade Procedural Cinema SFX Stems (48 kHz Stereo)
# ---------------------------------------------------------------------------
def synth_sfx_sword_clang() -> np.ndarray:
    """Massive anime sword-vs-twig parry: metallic clang + harmonic shimmer + impact thud."""
    dur = 1.45
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(101)

    # 1. Sharp metallic transient crack (0–18 ms)
    crack = rng.normal(0.0, 1.0, size=n) * np.exp(-t * 180.0)
    crack = signal.sosfilt(signal.butter(3, [1400.0, 11500.0], btype="bandpass", fs=SR, output="sos"), crack)

    # 2. Inharmonic tempered steel partials with stereo detune shimmer
    partials = [
        (784.0, 0.36, 3.8),
        (1318.5, 0.30, 4.4),
        (2146.0, 0.28, 3.2),
        (3380.0, 0.22, 4.8),
        (4890.0, 0.16, 6.2),
        (6720.0, 0.10, 8.5),
    ]
    ring_l = np.zeros(n, dtype=np.float64)
    ring_r = np.zeros(n, dtype=np.float64)
    for freq, amp, dec in partials:
        env = np.minimum(t / 0.002, 1.0) * np.exp(-t * dec)
        ring_l += np.sin(2.0 * np.pi * freq * t) * amp * env
        ring_r += np.sin(2.0 * np.pi * (freq * 1.0065) * t + 0.4) * amp * env

    # 3. Heavy parry punch thud
    thud_f = 155.0 * np.exp(-t * 28.0) + 48.0
    thud = np.sin(2.0 * np.pi * np.cumsum(thud_f) / SR) * np.exp(-t * 14.0) * 0.65

    left = np.tanh((crack * 1.2 + ring_l * 0.95 + thud) * 1.25) * 0.85
    right = np.tanh((crack * 1.15 + ring_r * 0.95 + thud) * 1.25) * 0.85
    fade = int(0.08 * SR)
    left[-fade:] *= np.linspace(1.0, 0.0, fade)
    right[-fade:] *= np.linspace(1.0, 0.0, fade)
    return np.stack([left, right], axis=1).astype(np.float32)


def synth_sfx_beam_blast() -> np.ndarray:
    """Anime golden energy beam charge + laser cannon detonation + Doppler sky launch."""
    dur = 2.40
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(202)

    # 0.00–0.28s rapid plasma charge, 0.28s MASSIVE BLAST!
    t_blast = 0.26
    charge_mask = np.clip(t / t_blast, 0.0, 1.0) * (t < t_blast)
    f_chg = 220.0 * (2.0 ** (3.4 * np.clip(t / t_blast, 0.0, 1.0)))
    chg = (
        np.sin(2.0 * np.pi * np.cumsum(f_chg) / SR) * 0.45
        + np.sin(2.0 * np.pi * np.cumsum(f_chg * 1.5) / SR) * 0.25
    ) * (charge_mask ** 1.6)

    # Post-blast plasma beam + seismic sub cannon
    tb = np.maximum(0.0, t - t_blast)
    active = (t >= t_blast).astype(np.float64)
    sub_f = 130.0 * np.exp(-tb * 9.5) + 34.0
    sub = np.sin(2.0 * np.pi * np.cumsum(sub_f) / SR) * np.minimum(tb / 0.006, 1.0) * np.exp(-tb * 1.9) * active

    # Stereo plasma roar
    nz_l = rng.normal(0.0, 1.0, size=n)
    nz_r = rng.normal(0.0, 1.0, size=n)
    sos_roar = signal.butter(3, [260.0, 5800.0], btype="bandpass", fs=SR, output="sos")
    roar_l = signal.sosfilt(sos_roar, nz_l) * np.minimum(tb / 0.01, 1.0) * np.exp(-tb * 1.55) * active
    roar_r = signal.sosfilt(sos_roar, nz_r) * np.minimum(tb / 0.01, 1.0) * np.exp(-tb * 1.55) * active

    # High-energy harmonic laser hum (G# harmonic shimmer)
    hum_f = 207.65 * (1.0 + 0.45 * np.exp(-tb * 6.0))
    hum = (
        np.tanh(np.sin(2.0 * np.pi * np.cumsum(hum_f) / SR) * 2.4) * 0.35
        + np.sin(2.0 * np.pi * np.cumsum(hum_f * 2.0) / SR) * 0.20
    ) * np.exp(-tb * 2.1) * active

    left = np.tanh((chg + sub * 1.05 + roar_l * 0.68 + hum) * 1.25) * 0.88
    right = np.tanh((chg + sub * 1.05 + roar_r * 0.68 + hum * 0.96) * 1.25) * 0.88
    fade = int(0.15 * SR)
    left[-fade:] *= np.linspace(1.0, 0.0, fade)
    right[-fade:] *= np.linspace(1.0, 0.0, fade)
    return np.stack([left, right], axis=1).astype(np.float32)


def synth_sfx_galaxy_boom() -> np.ndarray:
    """Cosmic galaxy portal tear + reverse vacuum inhale + black-hole sub-drop + stellar choir."""
    dur = 2.80
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(303)

    t_hit = 0.34
    # Reverse vacuum inhale (0.00 -> 0.34s)
    inh_env = np.where(t < t_hit, (t / t_hit) ** 2.6, 0.0)
    nz_in = signal.sosfilt(
        signal.butter(3, [400.0, 7500.0], btype="bandpass", fs=SR, output="sos"),
        rng.normal(0.0, 1.0, size=n),
    ) * inh_env * 0.85

    # Cosmic dimensional detonation at t_hit
    tb = np.maximum(0.0, t - t_hit)
    act = (t >= t_hit).astype(np.float64)
    # Ultra-deep black-hole sub sweep (115 Hz -> 29 Hz)
    sub_f = 88.0 * np.exp(-tb * 4.5) + 29.0
    sub = np.sin(2.0 * np.pi * np.cumsum(sub_f) / SR) * np.minimum(tb / 0.008, 1.0) * np.exp(-tb * 1.15) * act

    # Shimmering wide cosmic chord (G#2, D#3, G#3, B3, D#4, F#4)
    chord_hz = [103.83, 155.56, 207.65, 246.94, 311.13, 369.99, 622.25]
    choir_l = np.zeros(n, dtype=np.float64)
    choir_r = np.zeros(n, dtype=np.float64)
    for k, f0 in enumerate(chord_hz):
        wobble = 1.0 + 0.012 * np.sin(2.0 * np.pi * (1.8 + 0.4 * k) * tb)
        ph_l = 2.0 * np.pi * np.cumsum(f0 * wobble) / SR
        ph_r = 2.0 * np.pi * np.cumsum(f0 * 1.008 * wobble) / SR
        amp = 0.22 / (1.0 + 0.25 * k)
        env = np.minimum(tb / 0.03, 1.0) * np.exp(-tb * (0.95 + 0.12 * k)) * act
        choir_l += np.sin(ph_l) * amp * env
        choir_r += np.sin(ph_r) * amp * env

    # Dimensional crackle
    crk_l = signal.sosfilt(signal.butter(2, [900.0, 9000.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    crk_r = signal.sosfilt(signal.butter(2, [900.0, 9000.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    crk_env = np.minimum(tb / 0.005, 1.0) * np.exp(-tb * 2.4) * act

    left = np.tanh((nz_in + sub * 1.15 + choir_l * 0.95 + crk_l * crk_env * 0.42) * 1.2) * 0.88
    right = np.tanh((nz_in * 0.92 + sub * 1.15 + choir_r * 0.95 + crk_r * crk_env * 0.42) * 1.2) * 0.88
    fade = int(0.18 * SR)
    left[-fade:] *= np.linspace(1.0, 0.0, fade)
    right[-fade:] *= np.linspace(1.0, 0.0, fade)
    return np.stack([left, right], axis=1).astype(np.float32)


def synth_sfx_flick_shockwave() -> np.ndarray:
    """Supersonic straw-flick snap + 110ms vacuum silence + sky-splitting sonic boom shockwave!"""
    dur = 3.10
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(404)

    # 1. Crisp finger/straw flick SNAP at t = 0.00s (high transient crack + pitch flick)
    snap_env = np.exp(-t * 140.0)
    snap_tone = np.sin(2.0 * np.pi * np.cumsum(2600.0 * np.exp(-t * 95.0) + 420.0) / SR) * snap_env * 0.95
    snap_nz = signal.sosfilt(
        signal.butter(3, [1800.0, 13000.0], btype="bandpass", fs=SR, output="sos"),
        rng.normal(0.0, 1.0, size=n),
    ) * np.exp(-t * 210.0) * 1.15

    # 2. 115ms vacuum pull-in -> MASSIVE SONIC BOOM at t_boom = 0.13s!
    t_boom = 0.13
    tb = np.maximum(0.0, t - t_boom)
    act = (t >= t_boom).astype(np.float64)

    # Twin-stage seismic bass detonation (160 -> 26 Hz + secondary shockwave ripple at +0.18s)
    sub1_f = 145.0 * np.exp(-tb * 12.0) + 27.0
    sub1 = np.sin(2.0 * np.pi * np.cumsum(sub1_f) / SR) * np.minimum(tb / 0.004, 1.0) * np.exp(-tb * 1.10) * act
    tb2 = np.maximum(0.0, t - (t_boom + 0.17))
    act2 = (t >= (t_boom + 0.17)).astype(np.float64)
    sub2 = np.sin(2.0 * np.pi * 41.2 * tb2) * np.minimum(tb2 / 0.015, 1.0) * np.exp(-tb2 * 1.8) * act2 * 0.55

    # Supersonic air-tear whip + rolling cloud-crater thunder
    crack_l = signal.sosfilt(signal.butter(3, [400.0, 9500.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    crack_r = signal.sosfilt(signal.butter(3, [400.0, 9500.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    crack_env = np.minimum(tb / 0.003, 1.0) * np.exp(-tb * 3.8) * act

    thun_l = signal.sosfilt(signal.butter(3, [55.0, 650.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    thun_r = signal.sosfilt(signal.butter(3, [55.0, 650.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    thun_env = np.minimum(tb / 0.04, 1.0) * np.exp(-tb * 0.95) * act

    left = np.tanh((snap_tone + snap_nz + sub1 * 1.25 + sub2 + crack_l * crack_env * 0.95 + thun_l * thun_env * 0.72) * 1.25) * 0.90
    right = np.tanh((snap_tone + snap_nz * 0.95 + sub1 * 1.25 + sub2 + crack_r * crack_env * 0.95 + thun_r * thun_env * 0.72) * 1.25) * 0.90
    fade = int(0.22 * SR)
    left[-fade:] *= np.linspace(1.0, 0.0, fade)
    right[-fade:] *= np.linspace(1.0, 0.0, fade)
    return np.stack([left, right], axis=1).astype(np.float32)


# ---------------------------------------------------------------------------
# Micro-SFX Generators (Cinema Glue for Every Beat!)
# ---------------------------------------------------------------------------
def sfx_magic_circle() -> np.ndarray:
    """Crisp glowing arcane sigil chime + rising resonant hum."""
    dur = 0.75
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    notes = [415.30, 493.88, 622.25, 830.61, 1244.51]
    sig_l = np.zeros(n, dtype=np.float64)
    sig_r = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(notes):
        d = idx * 0.025
        tt = np.maximum(0.0, t - d)
        act = (t >= d).astype(np.float64)
        env = np.minimum(tt / 0.008, 1.0) * np.exp(-tt * 5.2) * act
        sig_l += np.sin(2.0 * np.pi * f * tt) * env * 0.24
        sig_r += np.sin(2.0 * np.pi * (f * 1.004) * tt) * env * 0.24
    return np.stack([sig_l, sig_r], axis=1).astype(np.float32)


def sfx_meteor_plunge() -> np.ndarray:
    """Fiery atmospheric whistle + descending plasma shriek."""
    dur = 1.65
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(505)
    f = 1650.0 * np.exp(-t * 1.15) + 190.0
    shriek = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 0.7 * 0.32
    fire_l = signal.sosfilt(signal.butter(3, [180.0, 3200.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    fire_r = signal.sosfilt(signal.butter(3, [180.0, 3200.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    env = (t / dur) ** 1.3 * np.exp(-np.maximum(0.0, t - 1.35) * 14.0)
    return np.stack([shriek + fire_l * env * 0.45, shriek * 0.94 + fire_r * env * 0.45], axis=1).astype(np.float32)


def sfx_eye_glint() -> np.ndarray:
    """Razor-sharp anime eye-open crystalline flash."""
    dur = 0.42
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    y = (
        0.55 * np.sin(2.0 * np.pi * 2489.0 * t)
        + 0.35 * np.sin(2.0 * np.pi * 3729.3 * t)
        + 0.20 * np.sin(2.0 * np.pi * 4978.0 * t)
    ) * np.minimum(t / 0.004, 1.0) * np.exp(-t * 11.5) * 0.45
    return np.stack([y, y], axis=1).astype(np.float32)


def sfx_titan_footsteps() -> np.ndarray:
    """Two earth-shattering colossal footsteps + seismic rubble."""
    dur = 1.95
    n = int(dur * SR)
    out = np.zeros((n, 2), dtype=np.float64)
    rng = np.random.default_rng(606)
    for step_t, pan in [(0.05, -0.22), (0.88, 0.22)]:
        i0 = int(step_t * SR)
        m = min(int(0.95 * SR), n - i0)
        tt = np.arange(m, dtype=np.float64) / SR
        f = 78.0 * np.exp(-tt * 9.0) + 28.0
        thud = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.minimum(tt / 0.008, 1.0) * np.exp(-tt * 3.4) * 0.90
        rubble = signal.sosfilt(
            signal.butter(3, [60.0, 480.0], btype="bandpass", fs=SR, output="sos"),
            rng.normal(0.0, 1.0, size=m),
        ) * np.exp(-tt * 4.5) * 0.45
        ang = (pan + 1.0) * 0.25 * math.pi
        out[i0 : i0 + m, 0] += (thud + rubble) * math.cos(ang)
        out[i0 : i0 + m, 1] += (thud + rubble) * math.sin(ang)
    return np.tanh(out * 1.15).astype(np.float32)


def sfx_heartbeat_buildup(dur: float = 2.15) -> np.ndarray:
    """4-beat accelerating visceral heartbeat + quiet rising tension before straw flick!"""
    n = int(dur * SR)
    out = np.zeros((n, 2), dtype=np.float64)
    # 4 accelerating lub-dub cycles
    hits = [0.08, 0.66, 1.18, 1.64]
    for idx, ht in enumerate(hits):
        gain = 0.65 + 0.12 * idx
        for sub_off, f0, g2 in [(0.0, 62.0, 1.0), (0.145, 50.0, 0.72)]:
            i0 = int((ht + sub_off) * SR)
            m = min(int(0.22 * SR), n - i0)
            if m <= 0:
                continue
            tt = np.arange(m, dtype=np.float64) / SR
            ff = f0 * np.exp(-tt * 14.0) + 34.0
            th = np.sin(2.0 * np.pi * np.cumsum(ff) / SR) * np.minimum(tt / 0.012, 1.0) * np.exp(-tt * 14.0) * gain * g2
            out[i0 : i0 + m, 0] += th
            out[i0 : i0 + m, 1] += th
    return np.tanh(out * 1.2).astype(np.float32)


def sfx_backflip_whoosh() -> np.ndarray:
    """Effortless acrobatic backflip air-whoosh + soft grass landing thump."""
    dur = 0.95
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(707)
    nz = signal.sosfilt(signal.butter(3, [250.0, 2800.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n))
    # Dual spin swooshes
    w1 = np.exp(-((t - 0.22) / 0.11) ** 2) * 0.55
    w2 = np.exp(-((t - 0.48) / 0.12) ** 2) * 0.50
    left = nz * (w1 * 1.1 + w2 * 0.75)
    right = nz * (w1 * 0.75 + w2 * 1.1)
    # Soft grass landing at 0.74s
    tl = np.maximum(0.0, t - 0.74)
    act = (t >= 0.74).astype(np.float64)
    land = np.sin(2.0 * np.pi * 72.0 * tl) * np.exp(-tl * 26.0) * act * 0.42
    return np.stack([left + land, right + land], axis=1).astype(np.float32)


def sfx_riser(dur: float = 0.48) -> np.ndarray:
    """Tight EDM/Phonk pitch + noise sweep leading directly into a drop downbeat."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(808)
    u = t / dur
    f = 180.0 * (2.0 ** (3.1 * u))
    siren = np.tanh(np.sin(2.0 * np.pi * np.cumsum(f) / SR) * 1.8) * (u ** 1.8) * 0.28
    nz = signal.sosfilt(
        signal.butter(3, [800.0, 9500.0], btype="bandpass", fs=SR, output="sos"),
        rng.normal(0.0, 1.0, size=n),
    ) * (u ** 2.1) * 0.48
    return np.stack([siren + nz, siren + nz * 0.95], axis=1).astype(np.float32)


def sfx_sub_drop(dur: float = 1.15) -> np.ndarray:
    """Cinematic chest-rattling bass bomb (115 Hz -> 34 Hz) for every Phonk drop hit."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = 82.0 * np.exp(-t * 5.2) + 34.0
    y = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * np.minimum(t / 0.005, 1.0) * np.exp(-t * 2.1) * 0.85
    y = np.tanh(y * 1.35) * 0.85
    return np.stack([y, y], axis=1).astype(np.float32)


# ---------------------------------------------------------------------------
# Studio-Grade Procedural Aura Phonk / Electro-Bass House Beat Engine (126 BPM)
# ---------------------------------------------------------------------------
def _make_kick(sr: int = SR) -> np.ndarray:
    """Punchy club four-on-the-floor kick: sub-sweep + transient beater click."""
    dur = 0.26
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(11)
    # Rapid pitch sweep 175 Hz -> 49 Hz (G#1 area)
    f = 128.0 * np.exp(-t * 58.0) + 49.0
    body = np.sin(2.0 * np.pi * np.cumsum(f) / sr) * np.minimum(t / 0.002, 1.0) * np.exp(-t * 11.5)
    # Tight crisp click for phone speakers
    click = np.sin(2.0 * np.pi * 1650.0 * t) * np.exp(-t * 320.0) * 0.42
    click += signal.sosfilt(
        signal.butter(2, [2000.0, 7500.0], btype="bandpass", fs=sr, output="sos"),
        rng.normal(0.0, 1.0, size=n),
    ) * np.exp(-t * 360.0) * 0.35
    k = np.tanh((body * 1.25 + click) * 1.45) * 0.92
    return k.astype(np.float64)


def _make_clap_snare(sr: int = SR) -> np.ndarray:
    """Stereo layered club clap (3 micro-flams) + tight 215 Hz snare body."""
    dur = 0.22
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(22)
    body = np.sin(2.0 * np.pi * (220.0 * np.exp(-t * 28.0) + 150.0) * t) * np.exp(-t * 24.0) * 0.48
    clap_l = np.zeros(n, dtype=np.float64)
    clap_r = np.zeros(n, dtype=np.float64)
    for ms, g in [(0.0, 0.70), (11.0, 0.85), (21.0, 1.0)]:
        i0 = int(ms * sr / 1000.0)
        m = n - i0
        if m <= 0:
            continue
        tt = np.arange(m, dtype=np.float64) / sr
        env = np.exp(-tt * (32.0 if ms < 18 else 16.5))
        clap_l[i0:] += rng.normal(0.0, 1.0, size=m) * env * g
        clap_r[i0:] += rng.normal(0.0, 1.0, size=m) * env * g
    sos = signal.butter(3, [950.0, 6200.0], btype="bandpass", fs=sr, output="sos")
    clap_l = signal.sosfilt(sos, clap_l) * 0.72 + body
    clap_r = signal.sosfilt(sos, clap_r) * 0.72 + body
    return np.tanh(np.stack([clap_l, clap_r], axis=1) * 1.25) * 0.78


def _make_hat(open_hat: bool = False, sr: int = SR) -> np.ndarray:
    dur = 0.22 if open_hat else 0.065
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(33 if open_hat else 44)
    # Metallic square cluster + crisp highpass noise
    metal = (
        np.sign(np.sin(2.0 * np.pi * 3420.0 * t)) * 0.25
        + np.sign(np.sin(2.0 * np.pi * 5180.0 * t)) * 0.20
        + rng.normal(0.0, 1.0, size=n) * 0.75
    )
    sos = signal.butter(3, 7200.0, btype="highpass", fs=sr, output="sos")
    y = signal.sosfilt(sos, metal) * np.exp(-t * (14.5 if open_hat else 68.0))
    return (y * (0.28 if open_hat else 0.22)).astype(np.float64)


def _make_cowbell(freq_hz: float, dur: float = 0.14, sr: int = SR) -> np.ndarray:
    """Signature Phonk 808 metallic cowbell accent."""
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float64) / sr
    sq = 0.60 * np.sign(np.sin(2.0 * np.pi * freq_hz * t)) + 0.40 * np.sign(np.sin(2.0 * np.pi * (freq_hz * 1.481) * t))
    sos = signal.butter(3, [freq_hz * 0.8, freq_hz * 4.5], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfilt(sos, sq) * np.minimum(t / 0.002, 1.0) * np.exp(-t * 22.0)
    return (np.tanh(y * 1.4) * 0.22).astype(np.float64)


def _make_crash(sr: int = SR) -> np.ndarray:
    dur = 1.65
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(55)
    sos = signal.butter(3, [4200.0, 14000.0], btype="bandpass", fs=sr, output="sos")
    cl = signal.sosfilt(sos, rng.normal(0, 1, n)) * np.minimum(t / 0.005, 1.0) * np.exp(-t * 2.4) * 0.34
    cr = signal.sosfilt(sos, rng.normal(0, 1, n)) * np.minimum(t / 0.005, 1.0) * np.exp(-t * 2.3) * 0.34
    return np.stack([cl, cr], axis=1)


def generate_aura_phonk_beat(
    total_s: float,
    sections: list[dict],
    drop_hits: list[float],
    bpm: float = BPM,
) -> np.ndarray:
    """
    Generate the complete 48 kHz stereo Aura Phonk / Bass-House master beat stem.
    `sections`: list of {"start": float, "end": float, "mode": str}
      Modes:
        - "full"        : full driving Aura Phonk beat (intro, Drop 1, Drop 2)
        - "groove_light": punchy kick + sub + filtered brass groove (under dialogue)
        - "dark_titan"  : ominous apocalyptic G#1/D#1 sub-drone + slow war-drums
        - "silence"     : HARD CUT silence (with 25ms click-free fade) for Asep's one-liners!
        - "climax"      : MAXIMUM OVERDRIVE Drop 3 (octave screaming lead + cowbell + 16th hats!)
    """
    n = int(round(total_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    beat_s = 60.0 / bpm
    step16 = beat_s / 4.0

    # --- 1. Build per-sample mode masks (smooth 25ms transitions so ZERO clicks) ---
    m_full = np.zeros(n, dtype=np.float64)
    m_light = np.zeros(n, dtype=np.float64)
    m_dark = np.zeros(n, dtype=np.float64)
    m_climax = np.zeros(n, dtype=np.float64)
    m_active = np.zeros(n, dtype=np.float64)

    for sec in sections:
        i0 = max(0, int(round(sec["start"] * SR)))
        i1 = min(n, int(round(sec["end"] * SR)))
        if i1 <= i0:
            continue
        mode = sec["mode"]
        if mode == "full":
            m_full[i0:i1] = 1.0
            m_active[i0:i1] = 1.0
        elif mode == "groove_light":
            m_light[i0:i1] = 1.0
            m_active[i0:i1] = 1.0
        elif mode == "dark_titan":
            m_dark[i0:i1] = 1.0
        elif mode == "climax":
            m_climax[i0:i1] = 1.0
            m_active[i0:i1] = 1.0
        # "silence" leaves all masks at 0.0!

    sm_k = np.ones(int(0.024 * SR), dtype=np.float64) / int(0.024 * SR)
    m_full = np.convolve(m_full, sm_k, mode="same")
    m_light = np.convolve(m_light, sm_k, mode="same")
    m_dark = np.convolve(m_dark, sm_k, mode="same")
    m_climax = np.convolve(m_climax, sm_k, mode="same")
    m_active = np.convolve(m_active, sm_k, mode="same")

    # --- 2. Real Sidechain Pump Curve locked to 126 BPM Four-on-the-Floor ---
    beat_phase = (t % beat_s) / beat_s
    # Dips cleanly to 0.14 at kick impact, blooms rapidly back to 1.0!
    sidechain = 0.14 + 0.86 * (1.0 - np.exp(-beat_phase * 7.8))

    # --- 3. Iconic 2-Bar (32-step) G# Phrygian Portamento Brass/Reese Lead & 808 Sub ---
    # MIDI G#3 = 56, A3 = 57, B3 = 59, C#4 = 61, D#4 = 63, F#3 = 54, E3 = 52, D#3 = 51
    # Tuple per step: (midi_note or None, accent_gain, glide_ms, pitch_dive_semitones)
    # 100% original menacing swagger bounce matching the viral aura groove energy!
    riff_32 = [
        # Bar 1 (steps 0..15)
        (56, 1.00, 12, -0.35), (56, 0.65, 25,  0.00), (None, 0.0, 10, 0.0), (57, 0.95, 42, -0.20),
        (56, 0.92, 30, -0.50), (None, 0.0, 10, 0.0),  (54, 0.88, 22,  0.00), (56, 1.00, 48, -0.25),
        (None, 0.0, 10, 0.0),  (59, 0.95, 38, -0.30), (57, 0.92, 45, -0.45), (None, 0.0, 10, 0.0),
        (56, 1.00, 18, -0.60), (56, 0.62, 20,  0.00), (54, 0.85, 28,  0.00), (56, 0.90, 32,  0.00),
        # Bar 2 (steps 16..31)
        (56, 1.00, 12, -0.35), (None, 0.0, 10, 0.0),  (63, 1.00, 52, -0.40), (61, 0.92, 44, -0.35),
        (59, 0.95, 40, -0.25), (None, 0.0, 10, 0.0),  (57, 0.95, 45, -0.50), (56, 0.90, 30,  0.00),
        (None, 0.0, 10, 0.0),  (54, 0.90, 26, -0.20), (52, 0.92, 36, -0.35), (51, 0.96, 40, -0.55),
        (56, 1.00, 35, -0.30), (None, 0.0, 10, 0.0),  (57, 0.95, 42, -0.70), (56, 0.88, 25,  0.00),
    ]
    # Sub-bass 808 root pattern (2 octaves below: G#1=32, A1=33, F#1=30, E1=28, D#1=27)
    sub_32 = [
        32, 32, 32, 33,  32, 32, 30, 32,  32, 32, 33, 33,  32, 32, 30, 32,
        32, 32, 32, 32,  35, 35, 33, 32,  32, 30, 28, 27,  32, 32, 33, 32,
    ]

    lead_freq = np.full(n, midi_to_hz(56.0), dtype=np.float64)
    lead_env = np.zeros(n, dtype=np.float64)
    sub_freq = np.full(n, midi_to_hz(32.0), dtype=np.float64)

    n_steps = int(math.ceil(total_s / step16)) + 1
    prev_hz = midi_to_hz(56.0)
    prev_sub_hz = midi_to_hz(32.0)

    for s_idx in range(n_steps):
        i0 = int(round(s_idx * step16 * SR))
        i1 = min(n, int(round((s_idx + 1) * step16 * SR)))
        if i0 >= n or i1 <= i0:
            break
        m_len = i1 - i0
        tt = np.arange(m_len, dtype=np.float64) / SR
        note, acc, glide_ms, dive = riff_32[s_idx % 32]
        sub_m = sub_32[s_idx % 32]
        tgt_sub = midi_to_hz(float(sub_m))
        sub_glide = np.exp(-tt / 0.022)
        sub_freq[i0:i1] = tgt_sub + (prev_sub_hz - tgt_sub) * sub_glide
        prev_sub_hz = tgt_sub

        if note is not None:
            tgt_hz = midi_to_hz(float(note))
            g_tau = max(0.008, glide_ms / 1000.0)
            glided = tgt_hz + (prev_hz - tgt_hz) * np.exp(-tt / g_tau)
            # Signature pitch-bend growl tail
            if dive != 0.0:
                dive_mult = 2.0 ** ((dive / 12.0) * (tt / step16) ** 1.6)
                glided *= dive_mult
            lead_freq[i0:i1] = glided
            # Punchy AD envelope per step
            env = np.minimum(tt / 0.006, 1.0) * (0.35 + 0.65 * np.exp(-tt * 7.5)) * acc
            lead_env[i0:i1] = env
            prev_hz = float(glided[-1])
        else:
            lead_freq[i0:i1] = prev_hz
            # Quick clean mute on rest steps for maximum rhythmic bounce!
            lead_env[i0:i1] = np.exp(-tt * 42.0) * 0.25

    # Synthesize 5-voice wide detuned supersaw + square sub growling brass/reese lead
    base_phase = 2.0 * np.pi * np.cumsum(lead_freq) / SR
    lead_l = np.zeros(n, dtype=np.float64)
    lead_r = np.zeros(n, dtype=np.float64)
    detune_voices = [(-15.0, 0.85, 0.25), (-6.5, 0.72, 0.45), (0.0, 0.65, 0.65), (6.5, 0.45, 0.72), (15.0, 0.25, 0.85)]
    for cents, gl, gr in detune_voices:
        ratio = 2.0 ** (cents / 1200.0)
        ph = base_phase * ratio
        # Band-limited-ish bright saw via 5 harmonics (zero harsh aliasing!)
        saw = (
            np.sin(ph)
            - 0.50 * np.sin(2.0 * ph)
            + 0.33 * np.sin(3.0 * ph)
            - 0.25 * np.sin(4.0 * ph)
            + 0.18 * np.sin(5.0 * ph)
            - 0.12 * np.sin(6.0 * ph)
        )
        lead_l += saw * gl
        lead_r += saw * gr

    # Add gritty square sub-octave (G#2) into lead for chest-thumping Phonk weight!
    sq_sub = np.tanh(np.sin(0.5 * base_phase) * 3.2) * 0.62
    lead_l = (lead_l * 0.34 + sq_sub) * lead_env
    lead_r = (lead_r * 0.34 + sq_sub) * lead_env

    # Octave-up screaming harmony for Climax Drop 3!
    oct_ph = base_phase * 2.0
    oct_lead = (np.sin(oct_ph) - 0.45 * np.sin(2.0 * oct_ph) + 0.25 * np.sin(3.0 * oct_ph)) * lead_env * 0.40
    lead_l += oct_lead * m_climax
    lead_r += oct_lead * m_climax * 0.94

    # Asymmetric brassy waveshaper + resonant mid-snarl presence
    lead_l = np.tanh(lead_l * 2.5 + 0.22 * (lead_l ** 2))
    lead_r = np.tanh(lead_r * 2.5 + 0.22 * (lead_r ** 2))
    sos_lead_hp = signal.butter(2, 115.0, btype="highpass", fs=SR, output="sos")
    sos_lead_lp = signal.butter(3, 4600.0, btype="lowpass", fs=SR, output="sos")
    lead_l = signal.sosfilt(sos_lead_lp, signal.sosfilt(sos_lead_hp, lead_l))
    lead_r = signal.sosfilt(sos_lead_lp, signal.sosfilt(sos_lead_hp, lead_r))

    # Light-mode muted low-pass version (for clean dialogue clarity)
    sos_muffle = signal.butter(3, 680.0, btype="lowpass", fs=SR, output="sos")
    lead_soft_l = signal.sosfilt(sos_muffle, lead_l) * 0.55
    lead_soft_r = signal.sosfilt(sos_muffle, lead_r) * 0.55

    # Combine full/climax vs light lead + real sidechain pumping!
    heavy_w = np.clip(m_full + m_climax * 1.15, 0.0, 1.15)
    lead_mix_l = (lead_l * heavy_w + lead_soft_l * m_light) * sidechain * 0.38
    lead_mix_r = (lead_r * heavy_w + lead_soft_r * m_light) * sidechain * 0.38

    # --- 4. Deep Mono-Tight 808 Sub-Bass ---
    sub_ph = 2.0 * np.pi * np.cumsum(sub_freq) / SR
    sub_wave = np.tanh(np.sin(sub_ph) * 1.45 + 0.20 * np.sin(2.0 * sub_ph)) * 0.42
    sub_env = (m_full * 1.0 + m_climax * 1.18 + m_light * 0.65) * sidechain
    sub_mix = sub_wave * sub_env

    # --- 5. Apocalyptic Dark Titan Drone (when Boss 3 eclipses the sun!) ---
    titan_drone = (
        0.55 * np.sin(2.0 * np.pi * 51.91 * t)
        + 0.35 * np.sin(2.0 * np.pi * 38.89 * t)
        + 0.22 * np.tanh(np.sin(2.0 * np.pi * 103.83 * t) * 2.5) * (0.55 + 0.45 * np.sin(2.0 * np.pi * 0.65 * t))
        + 0.14 * np.sin(2.0 * np.pi * 110.0 * t)  # sinister Phrygian minor 2nd rub!
    ) * m_dark * 0.38

    # --- 6. Drum Machine (Kick, Layered Clap/Snare, 16th Hi-Hats, Phonk Cowbell, Crash) ---
    drums = np.zeros((n, 2), dtype=np.float64)
    kick = _make_kick(SR)
    clap = _make_clap_snare(SR)
    ch = _make_hat(False, SR)
    oh = _make_hat(True, SR)
    crash = _make_crash(SR)
    cb_root = _make_cowbell(830.61, 0.12, SR)  # G#5
    cb_hi = _make_cowbell(987.77, 0.12, SR)    # B5
    cb_b2 = _make_cowbell(880.00, 0.12, SR)    # A5 (Phrygian spice!)

    hat_vels = [0.90, 0.34, 0.68, 0.40, 0.85, 0.32, 0.75, 0.46]

    for s_idx in range(n_steps):
        pos = int(round(s_idx * step16 * SR))
        if pos >= n:
            break
        act_v = float(m_active[pos])
        full_v = float(m_full[pos])
        clx_v = float(m_climax[pos])
        dark_v = float(m_dark[pos])
        step_in_bar = s_idx % 16

        # Dark Titan slow half-time war drum on beat 1 & 3
        if dark_v > 0.35 and step_in_bar in (0, 8):
            m = min(len(kick), n - pos)
            drums[pos : pos + m, 0] += kick[:m] * (0.75 * dark_v)
            drums[pos : pos + m, 1] += kick[:m] * (0.75 * dark_v)

        if act_v < 0.15:
            continue

        # Four-on-the-floor kick (steps 0, 4, 8, 12) + energetic ghost kick on 14 in climax!
        if step_in_bar in (0, 4, 8, 12) or (clx_v > 0.5 and step_in_bar == 14):
            kg = (0.98 if (full_v > 0.5 or clx_v > 0.5) else 0.72) * act_v
            if step_in_bar == 14:
                kg *= 0.65
            m = min(len(kick), n - pos)
            drums[pos : pos + m, 0] += kick[:m] * kg
            drums[pos : pos + m, 1] += kick[:m] * kg

        # Layered Clap/Snare on beats 2 & 4 (steps 4, 12)
        if step_in_bar in (4, 12):
            cg = (0.85 if (full_v > 0.5 or clx_v > 0.5) else 0.55) * act_v
            m = min(len(clap), n - pos)
            drums[pos : pos + m, :] += clap[:m, :] * cg

        # Crisp 16th Hi-Hat Groove + Open Hat on off-beat 8ths (steps 2, 6, 10, 14)
        if full_v > 0.4 or clx_v > 0.4:
            if step_in_bar in (2, 6, 10, 14):
                hg = (0.75 + 0.25 * clx_v) * act_v
                m = min(len(oh), n - pos)
                drums[pos : pos + m, 0] += oh[:m] * hg * 0.92
                drums[pos : pos + m, 1] += oh[:m] * hg * 1.08
            else:
                hg = hat_vels[step_in_bar % 8] * (0.72 + 0.30 * clx_v) * act_v
                m = min(len(ch), n - pos)
                pan_l = 1.08 if (s_idx % 2 == 0) else 0.90
                pan_r = 0.90 if (s_idx % 2 == 0) else 1.08
                drums[pos : pos + m, 0] += ch[:m] * hg * pan_l
                drums[pos : pos + m, 1] += ch[:m] * hg * pan_r
        else:
            # Groove-light 8th hats
            if step_in_bar % 2 == 0:
                hg = 0.48 * act_v
                m = min(len(ch), n - pos)
                drums[pos : pos + m, 0] += ch[:m] * hg
                drums[pos : pos + m, 1] += ch[:m] * hg

        # Syncopated Phonk Cowbell accent in Climax & heavy sections
        if (clx_v > 0.5 or full_v > 0.6) and step_in_bar in (0, 3, 6, 10, 14):
            cb = cb_root if step_in_bar in (0, 6) else (cb_b2 if step_in_bar in (3, 14) else cb_hi)
            cbg = (0.75 if clx_v > 0.5 else 0.36) * act_v
            m = min(len(cb), n - pos)
            drums[pos : pos + m, 0] += cb[:m] * cbg * 0.90
            drums[pos : pos + m, 1] += cb[:m] * cbg * 1.10

    # --- 7. Add Risers, Sub-Drops & Crash Cymbals on Every Exact Drop Hit! ---
    riser_clip = sfx_riser(dur=0.45)
    sub_drop_clip = sfx_sub_drop(dur=1.15)
    fx_layer = np.zeros((n, 2), dtype=np.float64)
    for dh in drop_hits:
        # Tight riser leading straight into the drop downbeat
        if dh > 0.46:
            i0 = int(round((dh - 0.45) * SR))
            m = min(len(riser_clip), n - i0)
            if i0 >= 0 and m > 0:
                fx_layer[i0 : i0 + m, :] += riser_clip[:m, :] * 0.72
        # Massive sub-drop + crash right on the downbeat!
        id0 = int(round(dh * SR))
        if 0 <= id0 < n:
            m1 = min(len(sub_drop_clip), n - id0)
            fx_layer[id0 : id0 + m1, :] += sub_drop_clip[:m1, :] * 0.85
            m2 = min(len(crash), n - id0)
            fx_layer[id0 : id0 + m2, :] += crash[:m2, :] * 0.88

    # --- 8. Bus Summing & Punchy Glue Soft-Clip ---
    out = np.zeros((n, 2), dtype=np.float64)
    out[:, 0] = lead_mix_l + sub_mix + titan_drone + drums[:, 0] * 0.68 + fx_layer[:, 0] * 0.72
    out[:, 1] = lead_mix_r + sub_mix + titan_drone * 0.96 + drums[:, 1] * 0.68 + fx_layer[:, 1] * 0.72

    # Gentle bus mastering saturation for club loudness & cohesion
    out = np.tanh(out * 1.18) * 0.88
    return out.astype(np.float32)


# ---------------------------------------------------------------------------
# VoxCPM2-4bit Synthesis with SHA-256 Cache & Anti-Hallucination Guard
# ---------------------------------------------------------------------------
def dynamic_max_tokens(text: str) -> int:
    words = len(text.split())
    if words <= 1:
        return 60
    if words <= 2:
        return 75
    if words <= 4:
        return 110
    return max(120, min(320, int(words * 24 + 55)))


def synth_all_voices() -> dict:
    # Enforce RULES-SUARA-VOXCPM2.md: ZERO '...' ellipses allowed in any TTS text!
    for k, (_, atxt) in VOICE_ANCHORS.items():
        assert "..." not in atxt, f"Ellipsis forbidden in anchor {k}: {atxt}"
    for lid, _, _, _, _, txt, _, _ in AURA_LINES:
        assert "..." not in txt, f"Ellipsis forbidden in line {lid}: {txt}"

    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    need_anchors = [k for k in VOICE_ANCHORS if not (ANCHOR_DIR / f"{k}_anchor.wav").is_file()]
    need_lines = []
    for lid, spk, char, ak, instr, txt, sub, fx in AURA_LINES:
        h = hashlib.sha256(f"{MODEL_ID}|{ak}|{instr}|{txt}|{fx}".encode()).hexdigest()[:16]
        if not (CLIPS_DIR / f"{lid}.wav").is_file() or cache.get(lid) != h:
            need_lines.append((lid, h))

    model = None
    mx = None
    if need_anchors or need_lines:
        import mlx.core as _mx
        from mlx_audio.tts.utils import load_model

        mx = _mx
        t0 = time.perf_counter()
        print(f"[VoxCPM2 Aura] Loading {MODEL_ID} ({len(need_anchors)} new anchors, {len(need_lines)} lines)...")
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2 Aura] Loaded in {time.perf_counter() - t0:.2f}s")

    anchors = {}
    for k, (instr, txt) in VOICE_ANCHORS.items():
        ap = ANCHOR_DIR / f"{k}_anchor.wav"
        if k in need_anchors:
            ch = [
                np.asarray(r.audio, dtype=np.float32).reshape(-1)
                for r in model.generate(
                    text=txt,
                    instruct=instr,
                    inference_timesteps=16,
                    cfg_value=2.2,
                    max_tokens=260,
                )
            ]
            w = norm_rms(trim_sil(np.concatenate(ch), SR), db=-18.0)
            sf.write(str(ap), w, SR, subtype="PCM_16")
            print(f"[ANCHOR] {k}: {len(w) / SR:.2f}s -> {ap.name}")
            del ch
            gc.collect()
            mx.clear_cache()
        else:
            w, _ = sf.read(str(ap), dtype="float32")
            if w.ndim > 1:
                w = w.mean(axis=1)
        if mx is not None:
            anchors[k] = mx.array(w)

    out = {}
    need_map = dict(need_lines)
    for lid, spk, char, ak, instr, txt, sub, fx in AURA_LINES:
        op = CLIPS_DIR / f"{lid}.wav"
        if lid in need_map:
            ct0 = time.perf_counter()
            mtok = dynamic_max_tokens(txt)
            ch = [
                np.asarray(r.audio, dtype=np.float32).reshape(-1)
                for r in model.generate(
                    text=txt,
                    ref_audio=anchors[ak],
                    instruct=instr,
                    inference_timesteps=16,
                    cfg_value=2.25,
                    max_tokens=mtok,
                )
            ]
            w_raw = trim_sil(np.concatenate(ch), SR)
            w_fx = apply_voice_fx(w_raw, fx, SR)
            sf.write(str(op), w_fx, SR, subtype="PCM_16")
            cache[lid] = need_map[lid]
            print(f"[GEN]   {lid}: {len(w_fx) / SR:.2f}s (max_tokens={mtok}, took {time.perf_counter() - ct0:.2f}s)")
            del ch
            gc.collect()
            mx.clear_cache()
        else:
            w_fx, _ = sf.read(str(op), dtype="float32")
            print(f"[CACHE] {lid}: {len(w_fx) / SR:.2f}s")

        out[lid] = {
            "id": lid,
            "speaker": spk,
            "character": char,
            "wav": w_fx,
            "duration": round(len(w_fx) / float(SR), 3),
            "text": txt,
            "sub": sub,
            "fx": fx,
        }

    if model is not None:
        del model
        gc.collect()
        if mx is not None:
            mx.clear_cache()

    CACHE_META.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n")
    return out


# ---------------------------------------------------------------------------
# Lipsync Exporter (24 fps Primary + 30 fps Companion)
# ---------------------------------------------------------------------------
def write_lipsync_csv(path: Path, fps: int, total_s: float, events: list[dict], lines: dict):
    n = int(round(total_s * SR))
    tf = int(round(total_s * fps))
    tracks = {
        "asep": np.zeros(n, dtype=np.float32),
        "ujang": np.zeros(n, dtype=np.float32),
        "pendekar": np.zeros(n, dtype=np.float32),
        "raksasa": np.zeros(n, dtype=np.float32),
    }
    for ev in events:
        # Voice-over lines ('_vo') do NOT animate on-screen mouths!
        spk = ev["speaker"]
        if spk not in tracks:
            continue
        w = lines[ev["id"]]["wav"]
        mono = w.mean(axis=1) if w.ndim > 1 else w
        i0 = int(round(ev["start"] * SR))
        i1 = min(n, i0 + len(mono))
        if i1 > i0 >= 0:
            tracks[spk][i0:i1] += np.abs(mono[: i1 - i0])

    rows = ["frame,time,asep_mouth,ujang_mouth,pendekar_mouth,raksasa_mouth"]
    spf = SR / float(fps)
    prev = {k: 0.0 for k in tracks}
    for fr in range(tf):
        s0, s1 = int(fr * spf), min(n, int((fr + 1) * spf))
        vals = []
        for k in ("asep", "ujang", "pendekar", "raksasa"):
            v = min(1.0, float(np.mean(tracks[k][s0:s1]) * 6.8)) if s1 > s0 else 0.0
            prev[k] = 0.58 * v + 0.42 * prev[k]
            vals.append(f"{prev[k]:.3f}")
        rows.append(f"{fr},{fr / float(fps):.4f}," + ",".join(vals))
    path.write_text("\n".join(rows) + "\n")


# ---------------------------------------------------------------------------
# FFmpeg 2-Pass Loudnorm Master (-14.0 LUFS / -1.0 dBTP for TikTok/Reels!)
# ---------------------------------------------------------------------------
def find_ffmpeg() -> str:
    for candidate in (shutil.which("ffmpeg"), "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if candidate and Path(candidate).is_file():
            return candidate
    raise FileNotFoundError("ffmpeg not found in PATH or /opt/homebrew/bin/ffmpeg")


def loudnorm_master(pre_wav: Path, master_wav: Path, target_lufs: float = -14.0, target_tp: float = -1.0):
    ff = find_ffmpeg()
    r1 = subprocess.run(
        [
            ff, "-y", "-i", str(pre_wav),
            "-af", f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=9:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    st = json.loads(r1.stderr[r1.stderr.rfind("{") : r1.stderr.rfind("}") + 1])
    ln = (
        f"loudnorm=I={target_lufs}:TP={target_tp}:LRA=9:"
        f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
        f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']}:linear=true"
    )
    subprocess.run(
        [
            ff, "-y", "-i", str(pre_wav),
            "-af", ln,
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            "-map_metadata", "-1", str(master_wav),
        ],
        capture_output=True, text=True, check=True,
    )
    print(f"[LOUDNORM] Input {st['input_i']} LUFS -> Master {target_lufs} LUFS / {target_tp} dBTP ({master_wav.name})")


# ---------------------------------------------------------------------------
# Build Reusable SFX Stems
# ---------------------------------------------------------------------------
def build_sfx_stems() -> dict[str, np.ndarray]:
    stems = {
        "sfx_sword_clang": synth_sfx_sword_clang(),
        "sfx_beam_blast": synth_sfx_beam_blast(),
        "sfx_galaxy_boom": synth_sfx_galaxy_boom(),
        "sfx_flick_shockwave": synth_sfx_flick_shockwave(),
    }
    for name, wav in stems.items():
        p = STEMS_DIR / f"{name}.wav"
        sf.write(str(p), wav, SR, subtype="PCM_16")
        print(f"[STEM]  {p.name}: {len(wav) / SR:.2f}s (48 kHz stereo)")
    return stems


# ---------------------------------------------------------------------------
# Master Timeline Assembly & Mixing
# ---------------------------------------------------------------------------
def snap_next_beat(t_s: float, min_gap: float = 0.0) -> float:
    """Snap timestamp cleanly to the nearest upcoming half-beat/beat grid for musical drops."""
    target = t_s + min_gap
    grid = BEAT_SEC * 0.5
    return round(math.ceil(target / grid) * grid, 3)


def produce_master(stems_only: bool = False):
    sfx_stems = build_sfx_stems()

    if stems_only:
        # Generate a 16-bar standalone demo beat stem so stems can be audited rapidly without MLX
        demo_dur = round(BAR_SEC * 16.0, 3)
        demo_secs = [
            {"start": 0.0, "end": BAR_SEC * 4, "mode": "full"},
            {"start": BAR_SEC * 4, "end": BAR_SEC * 5, "mode": "silence"},
            {"start": BAR_SEC * 5, "end": BAR_SEC * 9, "mode": "full"},
            {"start": BAR_SEC * 9, "end": BAR_SEC * 11, "mode": "dark_titan"},
            {"start": BAR_SEC * 11, "end": BAR_SEC * 12, "mode": "silence"},
            {"start": BAR_SEC * 12, "end": demo_dur, "mode": "climax"},
        ]
        demo_drops = [0.0, BAR_SEC * 5, BAR_SEC * 12]
        beat = generate_aura_phonk_beat(demo_dur, demo_secs, demo_drops, bpm=BPM)
        bp = STEMS_DIR / "aura_phonk_beat.wav"
        sf.write(str(bp), beat, SR, subtype="PCM_16")
        print(f"[STEMS-ONLY] Wrote standalone preview beat -> {bp} ({demo_dur:.2f}s)")
        return

    lines = synth_all_voices()

    # Build data-driven cinema timeline with exact Silence-Drop psychology!
    events = []
    cur = 0.0

    def add_line(lid: str, gap: float, pan: float = 0.0) -> dict:
        nonlocal cur
        cur = round(cur + gap, 3)
        it = lines[lid]
        s = cur
        e = round(s + it["duration"], 3)
        cur = e
        ev = {
            "id": lid,
            "speaker": it["speaker"],
            "character": it["character"],
            "start": s,
            "end": e,
            "duration": it["duration"],
            "pan": pan,
            "text": it["text"],
            "sub": it["sub"],
            "fx": it["fx"],
        }
        events.append(ev)
        return ev

    # --- ACT 0: HOOK (0.00s beam blast + Aura Phonk beat immediately!) ---
    hook_beam = 0.000
    cur = 0.22
    e_h1 = add_line("A01_Narator_Hook1", 0.0, pan=0.0)
    e_h2 = add_line("A02_Narator_Hook2", 0.18, pan=0.0)
    # 1 full bar of pure Phonk swag showcase before Boss 1 enters!
    boss1_start = snap_next_beat(e_h2["end"], min_gap=1.65)
    cur = boss1_start

    # --- ACT 1: BOSS 1 — PENDEKAR SOMBONG ---
    _ = add_line("A03_Pendekar_Challenge", 0.08, pan=0.20)
    _ = add_line("A04_Ujang_Warn", 0.16, pan=-0.20)
    _ = add_line("A05_Pendekar_Mock", 0.14, pan=0.20)
    e_u2 = add_line("A06_Ujang_Burn", 0.14, pan=-0.20)

    # Sword slash parry CLANG -> HARD-CUT SILENCE #1!
    sword_clash = round(e_u2["end"] + 0.24, 3)
    sil1_start = sword_clash
    cur = round(sword_clash + 0.34, 3)
    _ = add_line("A07_Pendekar_Huh", 0.0, pan=0.18)
    e_a1 = add_line("A08_Asep_Line1", 0.22, pan=0.0)
    asep_line1 = e_a1["start"]

    # Magic circle snap -> MASSIVE PHONK DROP #1 + Boss 1 launched into orbit!
    magic_circle = round(e_a1["end"] + 0.16, 3)
    drop1_hit = snap_next_beat(magic_circle, min_gap=0.34)
    sil1_end = drop1_hit
    boss1_launch = drop1_hit

    # ~2.5 bars of pure high-energy Aura Phonk drop showcase!
    cur = round(drop1_hit + BAR_SEC * 2.5, 3)

    # --- ACT 2: BOSS 2 — METEOR RAKSASA ---
    e_n2 = add_line("A09_Narator_Boss2", 0.0, pan=0.0)
    boss2_meteor = round(e_n2["end"] - 0.55, 3)  # meteor scream overlaps tail of narrator!
    asep_eye = round(e_n2["end"] + 0.58, 3)
    # HARD-CUT SILENCE #2 right as Asep opens ONE eye!
    sil2_start = asep_eye
    cur = round(asep_eye + 0.28, 3)
    e_a2 = add_line("A10_Asep_Line2", 0.0, pan=0.0)
    asep_line2 = e_a2["start"]

    # MASSIVE PHONK DROP #2 + COSMIC GALAXY PORTAL DETONATION!
    drop2_hit = snap_next_beat(e_a2["end"], min_gap=0.28)
    sil2_end = drop2_hit
    galaxy_portal = round(drop2_hit - 0.34, 3)  # reverse inhale leads straight into drop2_hit!

    # ~2.5 bars of pure high-energy Aura Phonk drop showcase!
    cur = round(drop2_hit + BAR_SEC * 2.5, 3)

    # --- ACT 3: BOSS 3 — RAKSASA AKHIR DUNIA ---
    _ = add_line("A11_Narator_Boss3a", 0.0, pan=0.0)
    e_n3b = add_line("A12_Narator_Boss3b", 0.18, pan=0.0)
    boss3_titan = round(e_n3b["end"] + 0.12, 3)
    # Beat shifts to ominous dark apocalyptic drone + giant footsteps!
    cur = round(boss3_titan + 0.55, 3)
    e_rk = add_line("A13_Raksasa_Doom", 0.0, pan=0.0)

    asep_stand = round(e_rk["end"] + 0.18, 3)
    cur = asep_stand
    e_ns = add_line("A14_Narator_Stand", 0.0, pan=0.0)

    # HARD-CUT SILENCE #3 right before Asep's coldest line!
    sil3_start = round(e_ns["end"] + 0.12, 3)
    cur = round(sil3_start + 0.24, 3)
    e_a3 = add_line("A15_Asep_Line3", 0.0, pan=0.0)
    asep_line3 = e_a3["start"]

    # 4-beat visceral HEARTBEAT buildup -> STRAW FLICK -> CLOUD-SPLITTING CLIMAX DROP #3!
    heartbeat_start = round(e_a3["end"] + 0.18, 3)
    straw_flick = round(heartbeat_start + 2.12, 3)
    # 0.13s supersonic vacuum inhale inside sfx_flick_shockwave lands right on drop3_hit!
    drop3_hit = round(straw_flick + 0.13, 3)
    sil3_end = drop3_hit
    cloud_crater = drop3_hit

    # ~4.25 bars (~8.1s) of MAXIMUM OVERDRIVE CLIMAX PHONK DROP!
    backflip = round(drop3_hit + BAR_SEC * 3.55, 3)
    climax_end = round(drop3_hit + BAR_SEC * 4.25, 3)

    # --- ACT 4: COMEDIC PAYOFF & SEAMLESS VIRAL LOOP ---
    # Beat cuts cleanly to quiet breezy aftermath after backflip landing!
    titan_sorry = round(climax_end + 0.32, 3)
    cur = titan_sorry
    e_sr = add_line("A16_Raksasa_Sorry", 0.0, pan=0.0)
    shush = round(e_sr["end"] + 0.28, 3)
    cur = shush
    e_sh = add_line("A17_Ujang_Shush", 0.0, pan=-0.16)
    loop_bridge = round(e_sh["end"] + 0.26, 3)
    cur = loop_bridge
    e_lp = add_line("A18_Narator_Loop", 0.0, pan=0.0)
    # Tight crisp end right after "Dan itulah kenapa," -> loops seamlessly into 0.00s!
    loop_end = round(e_lp["end"] + 0.14, 3)
    total_s = loop_end

    # --- Musical Sections & Silence-Drop Map ---
    sections = [
        {"start": 0.0,         "end": boss1_start, "mode": "full"},
        {"start": boss1_start, "end": sil1_start,  "mode": "groove_light"},
        {"start": sil1_start,  "end": sil1_end,    "mode": "silence"},
        {"start": drop1_hit,   "end": boss2_meteor,"mode": "full"},
        {"start": boss2_meteor,"end": sil2_start,  "mode": "groove_light"},
        {"start": sil2_start,  "end": sil2_end,    "mode": "silence"},
        {"start": drop2_hit,   "end": boss3_titan, "mode": "full"},
        {"start": boss3_titan, "end": sil3_start,  "mode": "dark_titan"},
        {"start": sil3_start,  "end": sil3_end,    "mode": "silence"},
        {"start": drop3_hit,   "end": climax_end,  "mode": "climax"},
        {"start": climax_end,  "end": loop_bridge, "mode": "silence"},
        {"start": loop_bridge, "end": total_s,     "mode": "full"},
    ]
    drop_hits = [0.0, drop1_hit, drop2_hit, drop3_hit, loop_bridge]

    # --- Generate & Save Reusable Master Aura Phonk Beat Stem ---
    beat_wav = generate_aura_phonk_beat(total_s, sections, drop_hits, bpm=BPM)
    beat_stem_path = STEMS_DIR / "aura_phonk_beat.wav"
    sf.write(str(beat_stem_path), beat_wav, SR, subtype="PCM_16")
    print(f"[STEM]  {beat_stem_path.name}: {total_s:.2f}s (126 BPM, 48 kHz stereo)")

    # --- Mix Dialogue, SFX & Sidechain-Ducked Beat ---
    n = int(round(total_s * SR))
    dlg_bus = np.zeros((n, 2), dtype=np.float32)
    sfx_bus = np.zeros((n, 2), dtype=np.float32)

    for ev in events:
        place_audio(dlg_bus, lines[ev["id"]]["wav"], ev["start"], gain=1.0, pan=ev["pan"])

    # Place all major reusable SFX stems + micro cinema glue SFX
    sfx_cues = [
        (sfx_stems["sfx_beam_blast"],      hook_beam,       0.72,  0.0),
        (sfx_stems["sfx_sword_clang"],     sword_clash,     0.98,  0.08),
        (sfx_magic_circle(),               magic_circle,    0.85,  0.0),
        (sfx_stems["sfx_beam_blast"],      boss1_launch - 0.26, 0.96, 0.0),
        (sfx_meteor_plunge(),              boss2_meteor,    0.82,  0.0),
        (sfx_eye_glint(),                  asep_eye,        0.88,  0.0),
        (sfx_stems["sfx_galaxy_boom"],     galaxy_portal,   0.98,  0.0),
        (sfx_titan_footsteps(),            boss3_titan,     0.92,  0.0),
        (sfx_heartbeat_buildup(2.15),      heartbeat_start, 0.96,  0.0),
        (sfx_stems["sfx_flick_shockwave"], straw_flick,     1.04,  0.0),
        (sfx_backflip_whoosh(),            backflip,        0.82,  0.0),
    ]
    for clip, ts, g, pan in sfx_cues:
        place_audio(sfx_bus, clip, ts, gain=g, pan=pan)

    # Subtle ambient village breeze during silence drops (so dead-silence feels cinematic, never digital-dead!)
    rng_air = np.random.default_rng(909)
    air = signal.sosfilt(
        signal.butter(2, [220.0, 1400.0], btype="bandpass", fs=SR, output="sos"),
        rng_air.normal(0.0, 1.0, size=n),
    ).astype(np.float32) * 0.0085
    air_st = np.stack([air, air * 0.95], axis=1)

    # Fast-attack, smooth-release speech ducker on beat bus (keeps drops at 100%, voices crystal clear!)
    dlg_env = np.abs(dlg_bus[:, 0]) + np.abs(dlg_bus[:, 1])
    k_atk = np.ones(int(SR * 0.045), dtype=np.float32) / int(SR * 0.045)
    k_rel = np.ones(int(SR * 0.140), dtype=np.float32) / int(SR * 0.140)
    speech_active = (np.convolve(dlg_env, k_atk, mode="same") > 0.016).astype(np.float32)
    duck = np.convolve(np.where(speech_active > 0.5, 0.44, 1.0).astype(np.float32), k_rel, mode="same")

    # Ensure beat bus length matches n cleanly
    if len(beat_wav) < n:
        beat_wav = np.pad(beat_wav, ((0, n - len(beat_wav)), (0, 0)))
    else:
        beat_wav = beat_wav[:n]

    pre_mix = dlg_bus * 1.12 + sfx_bus * 0.88 + (beat_wav * duck[:, None]) * 0.86 + air_st
    pk = float(np.max(np.abs(pre_mix)))
    if pk > 0.94:
        pre_mix *= 0.92 / pk

    pre_path = AUDIO_DIR / "Aura_Asep_pre.wav"
    master_path = AUDIO_DIR / "Aura_Asep_master.wav"
    sf.write(str(pre_path), pre_mix, SR, subtype="PCM_16")
    loudnorm_master(pre_path, master_path, target_lufs=-14.0, target_tp=-1.0)
    pre_path.unlink(missing_ok=True)

    # --- Export Lipsync CSVs (24 fps primary + 30 fps companion) ---
    lp24 = AUDIO_DIR / "lipsync_aura.csv"
    lp30 = AUDIO_DIR / "lipsync_aura_30fps.csv"
    write_lipsync_csv(lp24, FPS_PRIMARY, total_s, events, lines)
    write_lipsync_csv(lp30, FPS_ALT, total_s, events, lines)

    # --- Export Complete Beat-Synced Timeline JSON ---
    beats = {
        "hook_beam": hook_beam,
        "boss1_start": boss1_start,
        "sword_clash": sword_clash,
        "asep_line1": asep_line1,
        "magic_circle": magic_circle,
        "drop1_hit": drop1_hit,
        "boss1_launch": boss1_launch,
        "boss2_meteor": boss2_meteor,
        "asep_eye": asep_eye,
        "asep_line2": asep_line2,
        "galaxy_portal": galaxy_portal,
        "drop2_hit": drop2_hit,
        "boss3_titan": boss3_titan,
        "asep_stand": asep_stand,
        "asep_line3": asep_line3,
        "heartbeat_start": heartbeat_start,
        "straw_flick": straw_flick,
        "cloud_crater": cloud_crater,
        "drop3_hit": drop3_hit,
        "backflip": backflip,
        "climax_end": climax_end,
        "titan_sorry": titan_sorry,
        "shush": shush,
        "loop_bridge": loop_bridge,
        "loop_end": loop_end,
    }
    timeline = {
        "episode": "Aura_Asep",
        "title": "Asep Lagi Tidur Siang",
        "fps": FPS_PRIMARY,
        "fps_alt": FPS_ALT,
        "sample_rate": SR,
        "bpm": BPM,
        "beat_sec": round(BEAT_SEC, 6),
        "bar_sec": round(BAR_SEC, 6),
        "target_lufs": -14.0,
        "total_duration": total_s,
        "total_frames_24fps": int(round(total_s * FPS_PRIMARY)),
        "total_frames_30fps": int(round(total_s * FPS_ALT)),
        "master_wav": str(master_path),
        "lipsync_24fps": str(lp24),
        "lipsync_30fps": str(lp30),
        "stems": {
            "aura_phonk_beat": str(beat_stem_path),
            "sfx_sword_clang": str(STEMS_DIR / "sfx_sword_clang.wav"),
            "sfx_beam_blast": str(STEMS_DIR / "sfx_beam_blast.wav"),
            "sfx_galaxy_boom": str(STEMS_DIR / "sfx_galaxy_boom.wav"),
            "sfx_flick_shockwave": str(STEMS_DIR / "sfx_flick_shockwave.wav"),
        },
        "silence_windows": [
            {"id": "silence_1_boss1", "start": sil1_start, "end": sil1_end},
            {"id": "silence_2_boss2", "start": sil2_start, "end": sil2_end},
            {"id": "silence_3_boss3", "start": sil3_start, "end": sil3_end},
            {"id": "silence_4_payoff", "start": climax_end, "end": loop_bridge},
        ],
        "drop_hits": drop_hits,
        "sections": sections,
        "beats": beats,
        "lines": events,
    }
    tl_path = AUDIO_DIR / "timeline_aura.json"
    tl_path.write_text(json.dumps(timeline, indent=2, ensure_ascii=False) + "\n")
    print(
        f"[MASTER AURA] Complete! {master_path.name} ({total_s:.2f}s | "
        f"{timeline['total_frames_24fps']}f @24fps | {timeline['total_frames_30fps']}f @30fps)"
    )


def main():
    parser = argparse.ArgumentParser(description="Produce Aura Asep master audio, beat, SFX stems & VoxCPM2 voices.")
    parser.add_argument(
        "--stems-only",
        action="store_true",
        help="Generate only the procedural SFX stems + standalone preview beat (no MLX/VoxCPM2 load).",
    )
    args = parser.parse_args()
    produce_master(stems_only=args.stems_only)


if __name__ == "__main__":
    main()
