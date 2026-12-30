#!/usr/bin/env python3
"""
Film 03 · Talangin Dulu Ya — Episode 01 ("Temen Gue Ngaku Bokek")
Production Audio Pipeline (RULES-SUARA-VOXCPM2.md & RULES-HARDWARE-MAC.md compliant):
1. Casts 2 BRAND-NEW character voice anchors (Dika 26M & Rafi 27M) — ZERO reuse of Sari/Bima!
2. ZERO '...' ellipses in any TTS input — every pause is real Python silence between crisp clauses.
3. Per-line SHA-256 cache (clips/cache.json) so editing 1 line only regenerates that 1 line.
4. Outputs BOTH:
   - F03_E01_master_RAW.wav   (uncensored raw comedic acting, -15.0 LUFS)
   - F03_E01_master_BLEEP.wav (algo-safe comedic 1kHz bleep over bangsat/anjing, -15.0 LUFS)
   plus timeline_f03_e01.json and F03_E01_lipsync_30fps.csv (VO lines keep mouth frozen!).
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

EP_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/03-Talangin-Dulu-Ya/E01")
AUDIO_DIR = EP_ROOT / "Audio"
CLIPS_DIR = AUDIO_DIR / "clips"
ANCHOR_DIR = AUDIO_DIR / "anchors"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)
ANCHOR_DIR.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache.json"

# Brand-new neutral-warm character voice anchors (generated once & cached permanently!)
ANCHOR_SPECS = {
    "dika": (
        "Indonesian young man age 26 from Jakarta, natural warm slightly tired everyday conversational baritone-tenor voice, clear casual Jakarta accent, relaxed close-mic studio recording",
        "Halo, nama gue Dika. Hari ini gue lagi nongkrong santai di kafe dekat kantor.",
    ),
    "rafi": (
        "Indonesian young man age 27 from South Jakarta, bright upbeat smooth slightly smug confident higher tenor voice, breezy trendy Jaksel conversational accent, lively energetic studio recording",
        "Bro, santai aja kali! Hidup itu harus nikmatin proses dan self-reward dong.",
    ),
}

# STRICT ZERO '...' RULE! Every dramatic pause is a separate cleanly punctuated clip!
# Format: (id, speaker, anchor_key, instruct, text, sub_raw, sub_bleep, bleep_tail_sec)
LINES = [
    (
        "L01_Dika_VO_Hook",
        "dika_vo",
        "dika",
        "Indonesian young man internal monologue, dry deadpan sarcastic Jakarta street tone, exasperated disbelief, close-mic crisp delivery",
        "Gila. Temen gue satu ini emang paling muka tembok se-Jakarta.",
        "Temen gue satu ini\npaling muka tembok se-Jakarta.",
        "Temen gue satu ini\npaling muka tembok se-Jakarta.",
        0.0,
    ),
    (
        "L02a_Rafi_Broke",
        "rafi",
        "rafi",
        "Indonesian Jaksel young man speaking smoothly and casually with fake helplessness, breezy confident smug tone, natural Jakarta conversational speed",
        "Bro, cashflow gue lagi ketahan nih. Lagi bokek parah.",
        "\"Bro, cashflow gue lagi ketahan.\nLagi bokek parah.\"",
        "\"Bro, cashflow gue lagi ketahan.\nLagi bokek parah.\"",
        0.0,
    ),
    (
        "L02b_Rafi_Ask",
        "rafi",
        "rafi",
        "Indonesian Jaksel young man casually asking a friend to pay the bill with zero guilt, cheerful breezy rising question",
        "Lo talangin dulu ya yang ini?",
        "\"Lo talangin dulu ya yang ini?\"",
        "\"Lo talangin dulu ya yang ini?\"",
        0.0,
    ),
    (
        "L02c_Dika_Polite",
        "dika_live",
        "dika",
        "Indonesian young man overly polite people-pleaser tone, soft higher slightly awkward smiling voice",
        "Oh, iya santai aja, Raf. Gampang kok.",
        "\"Oh, iya santai aja, Raf.\nGampang kok.\"",
        "\"Oh, iya santai aja, Raf.\nGampang kok.\"",
        0.0,
    ),
    (
        "L03a_Dika_VO_Bokek",
        "dika_vo",
        "dika",
        "Indonesian young man internal monologue bursting into fast angry sarcastic Jakarta rant, punchy disbelief, energetic close-mic",
        "Bokek? Bokek bapak lo!",
        "Bokek? Bokek bapak lo!",
        "Bokek? Bokek bapak lo!",
        0.0,
    ),
    (
        "L03b_Dika_VO_Items",
        "dika_vo",
        "dika",
        "Indonesian young man fast intense sarcastic internal monologue listing annoying things angrily, crisp rapid Jakarta cadence",
        "Sepatu baru, matcha segalon, tas merah ngejreng!",
        "Sepatu baru, matcha segalon,\ntas merah ngejreng!",
        "Sepatu baru, matcha segalon,\ntas merah ngejreng!",
        0.0,
    ),
    (
        "L03c_Dika_VO_Bangsat",
        "dika_vo",
        "dika",
        "Indonesian young man venting angry raw Jakarta internal monologue, sharp furious punch on the last word, fast frustrated rant",
        "Isinya apaan, bangsat!",
        "Isinya apaan, bangsat!",
        "Isinya apaan, b*ngsat!",
        0.48,  # Covers 'bangsat' at end for BLEEP version!
    ),
    (
        "L03d_Dika_VO_Anjing",
        "dika_vo",
        "dika",
        "Indonesian young man angry exasperated Jakarta internal monologue rant, rapid sharp furious disbelief, firm punchy ending",
        "Utang lo bulan lalu aja belum lunas, anjing!",
        "Utang lo bulan lalu aja\nbelum lunas, anjing!",
        "Utang lo bulan lalu aja\nbelum lunas, anj*ng!",
        0.44,  # Covers 'anjing' at end for BLEEP version!
    ),
    (
        "L04a_Dika_SlipStart",
        "dika_live",
        "dika",
        "Indonesian young man starting to snap angrily out loud, tense sudden raised voice cutting off sharply",
        "Eh Raf, lo tuh beneran!",
        "\"Eh Raf, lo tuh beneran—\"",
        "\"Eh Raf, lo tuh beneran—\"",
        0.0,
    ),
    (
        "L04b_Dika_FakeSweet",
        "dika_live",
        "dika",
        "Indonesian young man instantly switching to overly cheerful high-pitched panicked fake-sweet compliment, nervous friendly smile",
        "Lucu banget sih sepatunya! Beli di mana?",
        "\"—lucu banget sepatunya!\nBeli di mana?\"",
        "\"—lucu banget sepatunya!\nBeli di mana?\"",
        0.0,
    ),
    (
        "L05a_Rafi_Smug",
        "rafi",
        "rafi",
        "Indonesian Jaksel young man beaming proudly and smugly, totally oblivious, breezy boastful friendly tone",
        "Wah, thanks Bro! Hasil self-reward nih. Rezeki anak sholeh.",
        "\"Wah thanks Bro! Self-reward nih.\nRezeki anak sholeh.\"",
        "\"Wah thanks Bro! Self-reward nih.\nRezeki anak sholeh.\"",
        0.0,
    ),
    (
        "L05b_Dika_DeadInside",
        "dika_live",
        "dika",
        "Indonesian young man totally dead inside, flat exhausted forced polite dry voice, low resigned energy",
        "Hehe. Mantap.",
        "\"Hehe. Mantap.\"",
        "\"Hehe. Mantap.\"",
        0.0,
    ),
    (
        "L06a_Rafi_Croffle",
        "rafi",
        "rafi",
        "Indonesian Jaksel young man shamelessly cheerful and casual adding more food to his friend's bill",
        "Oh ya, bungkusin croffle dua buat besok. Masukin bill lo sekalian ya!",
        "\"Bungkusin croffle dua buat besok.\nMasukin bill lo sekalian ya!\"",
        "\"Bungkusin croffle dua buat besok.\nMasukin bill lo sekalian ya!\"",
        0.0,
    ),
    (
        "L06b_Dika_VO_Menace",
        "dika_vo",
        "dika",
        "Indonesian young man internal monologue, quiet cold calm menacing dark determination, low close-mic steady statement",
        "Tarik napas, Dik. Besok gue tagih sekalian sama bunganya.",
        "Tarik napas, Dik.\nBesok gue tagih sama bunganya.",
        "Tarik napas, Dik.\nBesok gue tagih sama bunganya.",
        0.0,
    ),
]


def trim_silence(wav: np.ndarray, sr: int = SR, thresh_db: float = -38.0, pad_ms: float = 35.0) -> np.ndarray:
    if wav.size == 0:
        return wav
    thresh = 10.0 ** (thresh_db / 20.0) * max(float(np.max(np.abs(wav))), 1e-5)
    above = np.where(np.abs(wav) > thresh)[0]
    if above.size == 0:
        return wav
    pad = int(sr * pad_ms / 1000.0)
    s, e = max(0, int(above[0]) - pad), min(len(wav), int(above[-1]) + pad)
    out = wav[s:e].copy()
    f = min(int(sr * 0.010), len(out) // 4)
    if f > 1:
        out[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
        out[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return out


def normalize_rms(wav: np.ndarray, target_dbfs: float = -18.0, max_peak: float = 0.86) -> np.ndarray:
    rms = float(np.sqrt(np.mean(wav ** 2) + 1e-12))
    out = wav * ((10.0 ** (target_dbfs / 20.0)) / rms)
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    if peak > max_peak:
        out *= max_peak / peak
    return out.astype(np.float32)


def apply_inner_vo_eq(wav: np.ndarray, sr: int = SR) -> np.ndarray:
    """Crisp close-mic presence boost + subtle slapback interior feel so inner rant pops from live convo!"""
    b_hp, a_hp = signal.butter(2, 110.0, btype="highpass", fs=sr)
    y = signal.filtfilt(b_hp, a_hp, wav.astype(np.float64))
    b_pr, a_pr = signal.butter(2, [2000.0, 4600.0], btype="bandpass", fs=sr)
    y = y + 0.24 * signal.filtfilt(b_pr, a_pr, y)
    # Subtle 28ms interior proximity echo (10% wet)
    d = int(sr * 0.028)
    if len(y) > d:
        y[d:] += 0.10 * y[:-d]
    return normalize_rms(y.astype(np.float32), target_dbfs=-17.5, max_peak=0.87)


def apply_comic_bleep_tail(wav: np.ndarray, bleep_tail_sec: float, sr: int = SR) -> np.ndarray:
    """Replaces the final profanity word with a crisp 1kHz comedic TV censor bleep (keeps first 65ms consonant attack!)."""
    out = wav.copy()
    if bleep_tail_sec <= 0.0:
        return out
    n_bleep = min(int(sr * bleep_tail_sec), int(len(out) * 0.55))
    start = max(0, len(out) - n_bleep)
    # Keep first ~45ms consonant cue if possible, then crisp 1000Hz bleep
    i0 = min(len(out) - 1, start + int(sr * 0.045))
    i1 = len(out) - int(sr * 0.03)
    if i1 > i0 + int(sr * 0.08):
        n = i1 - i0
        t = np.arange(n, dtype=np.float64) / sr
        env = np.ones(n, dtype=np.float64)
        fade = min(int(sr * 0.008), n // 4)
        env[:fade] = np.linspace(0.0, 1.0, fade)
        env[-fade:] = np.linspace(1.0, 0.0, fade)
        bleep = (np.sin(2 * np.pi * 1000.0 * t) * 0.34 * env).astype(np.float32)
        out[i0:i1] = bleep
    return out


def synth_all_voices() -> dict:
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    need_anchors = [k for k in ANCHOR_SPECS if not (ANCHOR_DIR / f"{k}_Anchor.wav").is_file()]
    need_lines = []
    for lid, spk, akey, instr, txt, _, _, _ in LINES:
        h = hashlib.sha256(f"{MODEL_ID}|{akey}|{instr}|{txt}".encode()).hexdigest()[:16]
        if not (CLIPS_DIR / f"{lid}.wav").is_file() or cache.get(lid) != h:
            need_lines.append((lid, h))

    model = None
    if need_anchors or need_lines:
        t0 = time.perf_counter()
        print(f"[VoxCPM2] Loading {MODEL_ID} (anchors={len(need_anchors)}, lines={len(need_lines)})...")
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2] Loaded in {time.perf_counter() - t0:.2f}s")

    # 1. Generate brand-new Dika & Rafi voice anchors once!
    anchors = {}
    for akey, (instr, txt) in ANCHOR_SPECS.items():
        ap = ANCHOR_DIR / f"{akey}_Anchor.wav"
        if ap.is_file():
            w, _ = sf.read(str(ap), dtype="float32")
            if w.ndim > 1:
                w = w.mean(axis=1)
        else:
            ct0 = time.perf_counter()
            chunks = []
            for res in model.generate(text=txt, instruct=instr, inference_timesteps=16, cfg_value=2.2, max_tokens=420):
                chunks.append(np.asarray(res.audio, dtype=np.float32).reshape(-1))
            w = normalize_rms(trim_silence(np.concatenate(chunks), SR), target_dbfs=-18.5)
            sf.write(str(ap), w, SR, subtype="PCM_16")
            print(f"[ANCHOR] Created new {ap.name}: {len(w)/SR:.2f}s (took {time.perf_counter()-ct0:.2f}s)")
            del chunks
            gc.collect()
            mx.clear_cache()
        anchors[akey] = mx.array(w)

    # 2. Generate uncached dialogue lines locked to Dika / Rafi anchors
    results = {}
    need_map = dict(need_lines)
    for lid, speaker, akey, instr, txt, sub_raw, sub_bleep, bleep_sec in LINES:
        out_path = CLIPS_DIR / f"{lid}.wav"
        if lid in need_map:
            ct0 = time.perf_counter()
            chunks = []
            for res in model.generate(
                text=txt,
                ref_audio=anchors[akey],
                instruct=instr,
                inference_timesteps=16,
                cfg_value=2.25,
                max_tokens=420,
            ):
                chunks.append(np.asarray(res.audio, dtype=np.float32).reshape(-1))
            wav = trim_silence(np.concatenate(chunks), SR)
            # For L04a_Dika_SlipStart, crisp abrupt cut-off right at the end (simulates catching himself!)
            if lid == "L04a_Dika_SlipStart" and len(wav) > int(SR * 0.15):
                f_end = int(SR * 0.015)
                wav[-f_end:] *= np.linspace(1.0, 0.0, f_end, dtype=np.float32)
            wav = apply_inner_vo_eq(wav, SR) if speaker == "dika_vo" else normalize_rms(wav, target_dbfs=-18.2)
            sf.write(str(out_path), wav, SR, subtype="PCM_16")
            cache[lid] = need_map[lid]
            print(f"[GEN]    {lid}: {len(wav)/SR:.2f}s (took {time.perf_counter()-ct0:.2f}s)")
            del chunks
            gc.collect()
            mx.clear_cache()
        else:
            wav, _ = sf.read(str(out_path), dtype="float32")
            if wav.ndim > 1:
                wav = wav.mean(axis=1)
            print(f"[CACHE]  {lid}: {len(wav)/SR:.2f}s")

        results[lid] = {
            "id": lid,
            "speaker": speaker,
            "wav_raw": wav,
            "wav_bleep": apply_comic_bleep_tail(wav, bleep_sec, SR),
            "duration": round(len(wav) / float(SR), 3),
            "sub_raw": sub_raw,
            "sub_bleep": sub_bleep,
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
    buf[i0:i1, 0] += mono[:n] * (gain * math.cos(ang))
    buf[i0:i1, 1] += mono[:n] * (gain * math.sin(ang))


def synth_snap(sr: int = SR, pitch: float = 1900.0) -> np.ndarray:
    t = np.arange(int(sr * 0.055), dtype=np.float64) / sr
    rng = np.random.default_rng(11)
    y = (np.sin(2 * np.pi * pitch * t) * 0.4 + rng.normal(0.0, 0.35, size=len(t))) * np.exp(-t * 95.0)
    return (y * 0.45).astype(np.float32)


def synth_whoosh(sr: int = SR, dur: float = 0.16) -> np.ndarray:
    rng = np.random.default_rng(23)
    n = int(sr * dur)
    t = np.arange(n, dtype=np.float64) / sr
    sos = signal.butter(3, [350.0, 3200.0], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfilt(sos, rng.normal(0.0, 1.0, size=n))
    return (y * np.sin(np.pi * t / dur) * 0.26).astype(np.float32)


def synth_phone_buzz(sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * 0.36), dtype=np.float64) / sr
    pulse = ((t < 0.14) | ((t > 0.20) & (t < 0.34))).astype(np.float64)
    y = (np.sin(2 * np.pi * 155.0 * t) + 0.5 * np.sin(2 * np.pi * 310.0 * t)) * pulse * 0.28
    return y.astype(np.float32)


def synth_ice_clink(sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * 0.22), dtype=np.float64) / sr
    y = (0.55 * np.sin(2 * np.pi * 3150.0 * t) + 0.45 * np.sin(2 * np.pi * 4680.0 * t)) * np.exp(-t * 28.0)
    return (y * 0.24).astype(np.float32)


def synth_sub_hit(sr: int = SR, dur: float = 0.85) -> np.ndarray:
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    freq = 68.0 * np.exp(-t * 1.1) + 40.0
    y = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.minimum(t / 0.015, 1.0) * np.exp(-t * 3.0)
    return (y * 0.40).astype(np.float32)


def synth_cafe_lofi(total_s: float, rant_windows: list, sr: int = SR) -> np.ndarray:
    """Cozy upbeat Jakarta cafe lo-fi chords that HARD-DUCK to low heartbeat rumble during inner rants!"""
    n = int(round(total_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    out = np.zeros((n, 2), dtype=np.float64)

    # Cozy jazzy Rhodes lo-fi chords (Fmaj7 -> Em7 -> Dm7 -> Cmaj7)
    chords = [
        [174.61, 220.00, 261.63, 329.63],
        [164.81, 196.00, 246.94, 293.66],
        [146.83, 174.61, 220.00, 261.63],
        [130.81, 164.81, 196.00, 246.94],
    ]
    beat_s = 0.55
    cur, idx = 0.0, 0
    while cur < total_s - 0.1:
        ch = chords[(idx // 4) % len(chords)]
        i0 = int(cur * sr)
        nn = min(int(beat_s * 1.6 * sr), n - i0)
        tt = np.arange(nn, dtype=np.float64) / sr
        env = np.minimum(tt / 0.015, 1.0) * np.exp(-tt * 2.4)
        sig = sum(np.sin(2 * np.pi * f * tt) for f in ch) * 0.022 * env
        # Soft lo-fi hi-hat brush
        out[i0 : i0 + nn, 0] += sig * 0.96
        out[i0 : i0 + nn, 1] += sig * 1.04
        cur += beat_s
        idx += 1

    # Mask lo-fi OUT cleanly during inner rant windows, replacing with tense 54 Hz heartbeat pulse!
    lofi_mask = np.ones(n, dtype=np.float64)
    rant_bus = np.zeros(n, dtype=np.float64)
    for ws, we in rant_windows:
        i0, i1 = max(0, int(ws * sr)), min(n, int(we * sr))
        if i1 > i0:
            lofi_mask[i0:i1] = 0.04
            tr = t[i0:i1] - ws
            # Fast angry heartbeat thump (125 BPM)
            hb = np.sin(2 * np.pi * 54.0 * tr) * (np.maximum(0.0, np.sin(2 * np.pi * 2.08 * tr)) ** 6) * 0.22
            rant_bus[i0:i1] += hb

    # Smooth mask edges 40ms
    k = np.ones(int(sr * 0.04)) / int(sr * 0.04)
    lofi_mask = np.convolve(lofi_mask, k, mode="same")
    out[:, 0] = out[:, 0] * lofi_mask + rant_bus
    out[:, 1] = out[:, 1] * lofi_mask + rant_bus

    # Subtle cafe room murmur bed
    rng = np.random.default_rng(55)
    sos = signal.butter(2, [180.0, 950.0], btype="bandpass", fs=sr, output="sos")
    amb = signal.sosfilt(sos, rng.normal(0.0, 1.0, size=n)) * 0.015 * lofi_mask
    out[:, 0] += amb
    out[:, 1] += amb
    return out.astype(np.float32)


def master_with_loudnorm(pre: np.ndarray, out_wav: Path) -> None:
    tmp = out_wav.with_suffix(".pre.wav")
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ffmpeg, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{") : r1.stderr.rfind("}") + 1])
    ln = f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
    subprocess.run([ffmpeg, "-y", "-i", str(tmp), "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(out_wav)], capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)


def main():
    lines = synth_all_voices()

    cur = 0.25
    events = []

    def add(lid: str, pre_gap: float, pan: float = 0.0):
        nonlocal cur
        cur += pre_gap
        it = lines[lid]
        s, e = round(cur, 3), round(cur + it["duration"], 3)
        cur = e
        ev = {
            "id": lid, "speaker": it["speaker"], "start": s, "end": e,
            "duration": it["duration"], "pan": pan,
            "sub_raw": it["sub_raw"], "sub_bleep": it["sub_bleep"],
        }
        events.append(ev)
        return ev

    # B01: Hook (Bag drop + Snap to Dika internal monologue)
    b01_start = 0.0
    e1 = add("L01_Dika_VO_Hook", 0.0, pan=0.0)
    b01_end = round(e1["end"] + 0.18, 3)

    # B02: Live Convo Snap (Rafi "cashflow ketahan" -> Dika polite "oh iya santai")
    b02_start = b01_end
    cur = b02_start
    _ = add("L02a_Rafi_Broke", 0.10, pan=0.16)
    _ = add("L02b_Rafi_Ask", 0.18, pan=0.16)
    e2c = add("L02c_Dika_Polite", 0.22, pan=-0.16)
    b02_end = round(e2c["end"] + 0.16, 3)

    # B03: Inner Rant Volcano (Bokek bapak lo -> 3 items -> bangsat -> anjing!)
    b03_start = b02_end
    cur = b03_start
    e3a = add("L03a_Dika_VO_Bokek", 0.08, pan=0.0)
    e3b = add("L03b_Dika_VO_Items", 0.14, pan=0.0)
    e3c = add("L03c_Dika_VO_Bangsat", 0.16, pan=0.0)
    e3d = add("L03d_Dika_VO_Anjing", 0.18, pan=0.0)
    b03_end = round(e3d["end"] + 0.16, 3)

    # B04: Near-Slip Climax ("Eh Raf, lo tuh beneran—" [0.12s STOP] "Lucu banget sepatunya!")
    b04_start = b03_end
    cur = b04_start
    e4a = add("L04a_Dika_SlipStart", 0.08, pan=-0.12)
    slip_snap_t = round(e4a["end"] + 0.05, 3)
    e4b = add("L04b_Dika_FakeSweet", 0.14, pan=-0.12)
    b04_end = round(e4b["end"] + 0.22, 3)

    # B05: Peredaan Awkward Breath (Rafi proud self-reward -> 0.50s dead silence -> "Hehe. Mantap.")
    b05_start = b04_end
    cur = b05_start
    e5a = add("L05a_Rafi_Smug", 0.12, pan=0.16)
    clink_t = round(e5a["end"] + 0.22, 3)
    e5b = add("L05b_Dika_DeadInside", 0.50, pan=-0.14)
    b05_end = round(e5b["end"] + 0.28, 3)

    # B06: Rising Re-Hook (Rafi croffle -> PayLater buzz -> Dika cold menace VO!)
    b06_start = b05_end
    cur = b06_start
    e6a = add("L06a_Rafi_Croffle", 0.10, pan=0.16)
    buzz_t = round(e6a["end"] + 0.14, 3)
    e6b = add("L06b_Dika_VO_Menace", 0.42, pan=0.0)
    total_s = round(e6b["end"] + 1.25, 3)

    print(f"[TIMELINE F03-E01] Total = {total_s:.3f}s | B01 ..{b01_end} | B02 ..{b02_end} | B03 ..{b03_end} | B04 ..{b04_end} | B05 ..{b05_end} | B06 ..{total_s}")

    n = int(round(total_s * SR))
    sfx_bus = np.zeros((n, 2), dtype=np.float32)
    place_stereo(sfx_bus, synth_snap(SR, 1850.0), 0.18, gain=0.75)
    place_stereo(sfx_bus, synth_snap(SR, 2100.0), b03_start, gain=0.88)
    place_stereo(sfx_bus, synth_whoosh(SR), e3b["start"], gain=0.75)
    place_stereo(sfx_bus, synth_whoosh(SR), e3b["start"] + 0.95, gain=0.75)
    place_stereo(sfx_bus, synth_whoosh(SR), e3c["start"], gain=0.82)
    place_stereo(sfx_bus, synth_snap(SR, 2400.0), slip_snap_t, gain=0.70)
    place_stereo(sfx_bus, synth_ice_clink(SR), clink_t, gain=0.82, pan=-0.15)
    place_stereo(sfx_bus, synth_phone_buzz(SR), buzz_t, gain=0.85, pan=-0.10)
    place_stereo(sfx_bus, synth_sub_hit(SR), e6b["start"] - 0.05, gain=0.88)

    rant_windows = [(0.18, b01_end), (b03_start, b04_start), (buzz_t + 0.25, total_s)]
    music_bus = synth_cafe_lofi(total_s, rant_windows, SR)

    for variant, key, fname in [
        ("RAW", "wav_raw", "F03_E01_master_RAW.wav"),
        ("BLEEP", "wav_bleep", "F03_E01_master_BLEEP.wav"),
    ]:
        dlg = np.zeros((n, 2), dtype=np.float32)
        for ev in events:
            place_stereo(dlg, lines[ev["id"]][key], ev["start"], gain=1.0, pan=ev["pan"])
        env = np.abs(dlg[:, 0]) + np.abs(dlg[:, 1])
        k = np.ones(int(SR * 0.12), dtype=np.float32) / int(SR * 0.12)
        duck = np.convolve(np.where(np.convolve(env, k, mode="same") > 0.015, 0.56, 1.0).astype(np.float32), k, mode="same")
        pre = dlg * 1.05 + sfx_bus * 0.85 + (music_bus * duck[:, None]) * 0.92
        pk = float(np.max(np.abs(pre)))
        if pk > 0.92:
            pre *= 0.90 / pk
        out_p = AUDIO_DIR / fname
        master_with_loudnorm(pre, out_p)
        print(f"[MASTER {variant}] Saved -> {out_p.name}")

    # Lip-sync 30fps CSV (dika_vo keeps mouth CLOSED/FROZEN!)
    total_frames = int(round(total_s * FPS))
    dika_live = np.zeros(n, dtype=np.float32)
    rafi_live = np.zeros(n, dtype=np.float32)
    dika_vo = np.zeros(n, dtype=np.float32)
    for ev in events:
        w = lines[ev["id"]]["wav_raw"]
        i0, i1 = int(round(ev["start"] * SR)), min(n, int(round(ev["start"] * SR)) + len(w))
        if i1 <= i0:
            continue
        if ev["speaker"] == "dika_live":
            dika_live[i0:i1] += np.abs(w[: i1 - i0])
        elif ev["speaker"] == "rafi":
            rafi_live[i0:i1] += np.abs(w[: i1 - i0])
        elif ev["speaker"] == "dika_vo":
            dika_vo[i0:i1] += np.abs(w[: i1 - i0])

    rows = ["frame,time,dika_mouth,rafi_mouth,dika_vo_energy"]
    spf = SR / float(FPS)
    dp = rp = vp = 0.0
    for fr in range(total_frames):
        s0, s1 = int(fr * spf), min(n, int((fr + 1) * spf))
        dm = min(1.0, float(np.mean(dika_live[s0:s1]) * 7.2)) if s1 > s0 else 0.0
        rm = min(1.0, float(np.mean(rafi_live[s0:s1]) * 7.2)) if s1 > s0 else 0.0
        ve = min(1.0, float(np.mean(dika_vo[s0:s1]) * 7.2)) if s1 > s0 else 0.0
        dp, rp, vp = 0.55 * dm + 0.45 * dp, 0.55 * rm + 0.45 * rp, 0.55 * ve + 0.45 * vp
        rows.append(f"{fr},{fr/FPS:.4f},{dp:.3f},{rp:.3f},{vp:.3f}")
    (AUDIO_DIR / "F03_E01_lipsync_30fps.csv").write_text("\n".join(rows) + "\n")

    timeline = {
        "fps": FPS, "sample_rate": SR, "total_duration": total_s, "total_frames": total_frames,
        "beats": {
            "b01_start": b01_start, "b01_end": b01_end,
            "b02_start": b02_start, "b02_end": b02_end,
            "b03_start": b03_start, "items_t": e3b["start"], "bangsat_t": e3c["start"], "anjing_t": e3d["start"], "b03_end": b03_end,
            "b04_start": b04_start, "slip_snap": slip_snap_t, "b04_end": b04_end,
            "b05_start": b05_start, "clink_t": clink_t, "b05_end": b05_end,
            "b06_start": b06_start, "buzz_t": buzz_t, "menace_t": e6b["start"], "b06_end": total_s,
        },
        "lines": events,
    }
    (AUDIO_DIR / "timeline_f03_e01.json").write_text(json.dumps(timeline, indent=2, ensure_ascii=False) + "\n")
    print(f"[EXPORT] Wrote timeline_f03_e01.json & lipsync CSV ({total_frames} frames)")


if __name__ == "__main__":
    main()
