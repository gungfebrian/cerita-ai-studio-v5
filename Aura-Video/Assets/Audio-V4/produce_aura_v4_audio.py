#!/usr/bin/env python3
"""
AURA-VIDEO V4 — ULTRA-HUMAN ENDING AUDIO & THUNDEROUS IMAX CINEMA SFX ENGINE
"ASEP: AURA JOMOK ATAP LANGIT (V4)"

Upgrades over V3:
1. Fast-reuses already-audited ultra-human V3 clips (L01..L16, L18) & studio anchors directly from Assets/Audio-V3/.
2. Synthesizes ONLY the brand-new crystal-clear comedy ending L17 with VoxCPM2-4bit
   (cfg_value=2.0, inference_timesteps=20, 3-take audition, short Bahasa Indonesia acting instruct):
   - Speaker: alien_cmd (peeking over rooftop parapet waving white flag — clean crisp open-air voice, ZERO static radio!)
   - Text: "Ampun Bang Asep! Kita salah alamat! Lanjut bobo cantiknya, Bang!"
   - mouth_lipsync_char: "alien_cmd" (routed directly into alien_cmd 24fps lip-sync curve!)
3. Upgrades ALL 4 VFX SFX stems to TRUE STEREO thunderous IMAX/cinema impact ("MENGGELEGAR") with
   sidechain beat-ducking during SFX peaks so sub-bass shockwaves hit cleanly without phase mud.
4. Exports:
   - Aura_V4_Asep_master.wav (48 kHz stereo, -15.0 LUFS / -1.0 dBTP)
   - timeline_aura_v4.json
   - lipsync_aura_v4.csv (24 fps normalized loudness)
   - stems/cosmic_jomok_beat_128bpm.wav & stems/sfx_v4_*.wav
"""
import csv
import gc
import hashlib
import json
import math
import shutil
import subprocess
import time
from pathlib import Path

import mlx.core as mx
import numpy as np
import soundfile as sf
from mlx_audio.tts.utils import load_model
from scipy import signal

SR = 48000
FPS = 24
BPM = 128.0
BEAT_S = 60.0 / BPM
MODEL_ID = "mlx-community/VoxCPM2-4bit"

ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video")
BIBLE_JSON = ROOT / "V3-Bible" / "beat_contract_v3.json"
V3_AUDIO_DIR = ROOT / "Assets" / "Audio-V3"
AUDIO_DIR = ROOT / "Assets" / "Audio-V4"
ANCHOR_DIR = AUDIO_DIR / "anchors"
CLIPS_DIR = AUDIO_DIR / "clips"
TAKES_DIR = AUDIO_DIR / "takes_l17"
STEMS_DIR = AUDIO_DIR / "stems"
for d in (AUDIO_DIR, ANCHOR_DIR, CLIPS_DIR, TAKES_DIR, STEMS_DIR):
    d.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache_v4.json"

# Brand-new V4 crystal-clear comedy surrender ending (L17)
L17_V4_OVERRIDE = {
    "speaker": "alien_cmd",
    "mouth_lipsync_char": "alien_cmd",
    "anchor": "alien_cmd",
    "dsp_chain": "alien_surrender_clean",
    "target_ending": "shout",
    "pan": 0.0,
    "max_dur_s": 4.9,
    "tts_text": "Ampun Bang Asep! Kita salah alamat! Lanjut bobo cantiknya, Bang!",
    "subtitle_display": "\"Ampun Bang Asep! Kita salah alamat!\nLanjut bobo cantiknya, Bang!\"",
    "subtitle_style_key": "alien_surrender",
    "instruct": "pria panik gugup sopan dan ketakutan minta ampun cepat seperti salah masuk rumah, ekspresif dan jelas",
}


def sync_v3_reusable_assets():
    """Copy already-audited studio anchors + L01..L16, L18 WAVs from Audio-V3 into Audio-V4."""
    v3_anchors = V3_AUDIO_DIR / "anchors"
    for p in sorted(v3_anchors.glob("studio_*.wav")):
        dst = ANCHOR_DIR / p.name
        if not dst.is_file() or dst.stat().st_size != p.stat().st_size:
            shutil.copy2(p, dst)
    v3_clips = V3_AUDIO_DIR / "clips"
    reused = [f"L{i:02d}.wav" for i in range(1, 17)] + ["L18.wav"]
    for fn in reused:
        src = v3_clips / fn
        if not src.is_file():
            raise FileNotFoundError(f"Missing required V3 audited clip: {src}")
        dst = CLIPS_DIR / fn
        if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
    print(f"[REUSE V3] Synced {len(reused)} audited clips (L01..L16, L18) & studio anchors -> {AUDIO_DIR}", flush=True)


def trim_breath_preserving_l17(wav: np.ndarray, sr: int = SR, thresh_db: float = -48.0, pad_ms: float = 140.0) -> np.ndarray:
    """Preserves natural breath, exclamation tails, and short final word ('Bang!') after comic comma pauses."""
    if wav.size == 0:
        return wav
    wav = wav.astype(np.float32)
    win = int(sr * 0.025)
    rms = np.sqrt(np.convolve(wav ** 2, np.ones(win) / win, mode="same") + 1e-12)
    thr = (10.0 ** (thresh_db / 20.0)) * max(float(np.max(rms)), 1e-5)
    active = rms > thr
    if not np.any(active):
        return wav
    idx = np.where(active)[0]
    i0 = int(idx[0])
    i1 = int(idx[-1])
    # Only drop genuine trailing hallucination burps (>0.55s silence gap AND <0.12s blip)
    gap_thresh = int(sr * 0.55)
    in_run = False
    runs = []
    rs = 0
    for k in range(i0, i1 + 1):
        if active[k] and not in_run:
            rs = k
            in_run = True
        elif not active[k] and in_run:
            runs.append((rs, k - 1))
            in_run = False
    if in_run:
        runs.append((rs, i1))
    kept_end = runs[0][1]
    for prev_r, cur_r in zip(runs, runs[1:]):
        gap = cur_r[0] - prev_r[1]
        cur_len = cur_r[1] - cur_r[0]
        if gap > gap_thresh and cur_len < int(sr * 0.12):
            break
        kept_end = cur_r[1]
    pad = int(sr * pad_ms / 1000.0)
    a = max(0, i0 - pad)
    b = min(wav.size, kept_end + pad)
    out = wav[a:b].copy()
    f = min(int(sr * 0.008), max(1, out.size // 8))
    if f > 4:
        out[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
        out[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return out


def score_l17_take(wav: np.ndarray, text: str) -> float:
    dur = wav.size / float(SR)
    n_words = max(1, len(text.split()))  # 10 words
    # Fast panicked apology: ideal 2.9s - 4.6s
    score = 100.0
    if dur < 2.6:
        score -= (2.6 - dur) * 95.0
    elif dur > 5.0:
        score -= (dur - 5.0) * 60.0
    else:
        # Slight bonus for punchy energetic pacing around 3.3-4.3s
        score += max(0.0, 10.0 - abs(dur - 3.75) * 6.0)
    pk = float(np.max(np.abs(wav)))
    rms = float(np.sqrt(np.mean(wav ** 2) + 1e-12))
    if rms < 0.015:
        score -= 80.0
    if pk > 0.995:
        score -= 10.0
    # Ensure final 20% has real vocal energy (didn't cut off "Bang!")
    tail_rms = float(np.sqrt(np.mean(wav[int(wav.size * 0.72):int(wav.size * 0.96)] ** 2) + 1e-12))
    if tail_rms < rms * 0.25:
        score -= 35.0
    return score


def apply_alien_surrender_clean_dsp(wav: np.ndarray) -> np.ndarray:
    """1000% crystal-clear helmet-off rooftop voice (dedi_clean style + ultra-light open-air sheen).
    ZERO radio bandpass, ZERO static, ZERO squelch, ZERO destructive saturation."""
    x = wav.astype(np.float64)
    x -= np.mean(x)
    # Clean 85 Hz HPF
    x = signal.sosfilt(signal.butter(2, 85.0, btype="highpass", fs=SR, output="sos"), x)
    # Subtle +1.4 dB vocal clarity lift (2.4 - 5.2 kHz) for crisp Indonesian articulation
    pres = signal.sosfilt(signal.butter(2, [2400.0, 5200.0], btype="bandpass", fs=SR, output="sos"), x)
    x = x + 0.16 * pres
    # Ultra-light clean rooftop open-air reflection (6% wet, 180ms fast outdoor decay)
    rng = np.random.default_rng(404)
    ir_n = int(0.18 * SR)
    tt = np.arange(ir_n) / SR
    ir = signal.sosfilt(signal.butter(2, [300.0, 4800.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, ir_n)) * np.exp(-tt * 22.0)
    ir /= (np.sqrt(np.sum(ir ** 2)) + 1e-9)
    wet = signal.fftconvolve(x, ir, mode="full")[:x.size + int(0.08 * SR)]
    dry = np.pad(x, (0, wet.size - x.size))
    x = dry * 0.96 + wet * 0.06
    # Transparent gentle 2.2:1 soft compressor (identical to dedi_clean)
    win = int(SR * 0.015)
    env = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, mode="same") + 1e-12)
    thresh, ratio = 0.22, 2.2
    gain = np.where(env > thresh, (thresh + (env - thresh) / ratio) / np.maximum(env, 1e-9), 1.0)
    x = x * gain
    # Match V3 studio voice loudness (-15.5 dBFS RMS)
    rms = float(np.sqrt(np.mean(x ** 2) + 1e-12))
    x *= 0.170 / rms
    pk = float(np.max(np.abs(x)))
    if pk > 0.88:
        x *= 0.86 / pk
    return x.astype(np.float32)


def synth_only_l17_v4(force_take: int | None = None) -> Path:
    """Synthesizes ONLY L17 with VoxCPM2-4bit (cfg=2.0, steps=20, 3-take audition)."""
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    tts_txt = L17_V4_OVERRIDE["tts_text"]
    inst = L17_V4_OVERRIDE["instruct"]
    sig = hashlib.sha256(json.dumps(["L17", "alien_cmd", inst, tts_txt, "v4_surrender_clean_cfg20_s20"]).encode()).hexdigest()[:16]
    cp = CLIPS_DIR / "L17.wav"

    if cp.is_file() and cache.get("L17") == sig and force_take is None:
        d = sf.info(str(cp)).duration
        print(f"[CACHE V4] L17 already synthesized ({d:.2f}s)", flush=True)
        return cp

    if force_take is not None:
        tk_path = TAKES_DIR / f"L17_take{force_take}.wav"
        if tk_path.is_file():
            shutil.copy2(tk_path, cp)
            cache["L17"] = sig
            cache["L17_selected_take"] = force_take
            CACHE_META.write_text(json.dumps(cache, indent=2) + "\n")
            print(f"[SWAP V4]  Selected take {force_take} -> {cp}", flush=True)
            return cp

    ref_wav = str(ANCHOR_DIR / "studio_alien_cmd.wav")
    print(f"[VoxCPM2 V4] Loading {MODEL_ID} for L17 ONLY (3-take audition, cfg=2.0, steps=20)...", flush=True)
    t0 = time.perf_counter()
    model = load_model(MODEL_ID)
    print(f"[VoxCPM2 V4] Loaded in {time.perf_counter() - t0:.2f}s", flush=True)

    prompt = f"({inst}){tts_txt}"
    best_wav = None
    best_sc = -1e9
    best_tk = 0
    seeds = [20260417, 20260531, 20260719]
    for tk, sd in enumerate(seeds):
        g0 = time.perf_counter()
        mx.random.seed(sd)
        chunks = []
        for res in model.generate(
            text=prompt,
            ref_audio=ref_wav,
            cfg_value=2.0,
            inference_timesteps=20,
            max_tokens=620,
        ):
            chunks.append(np.array(res.audio, dtype=np.float32).reshape(-1))
        raw = np.concatenate(chunks) if chunks else np.zeros(SR, dtype=np.float32)
        trimmed = trim_breath_preserving_l17(raw, SR, thresh_db=-48.0, pad_ms=140.0)
        proc = apply_alien_surrender_clean_dsp(trimmed)
        sf.write(str(TAKES_DIR / f"L17_take{tk}.wav"), proc, SR, subtype="PCM_16")
        sc = score_l17_take(trimmed, tts_txt)
        print(f"  [TAKE {tk}] dur={proc.size / SR:.2f}s score={sc:.1f} gen={time.perf_counter() - g0:.1f}s", flush=True)
        if sc > best_sc:
            best_sc = sc
            best_wav = proc
            best_tk = tk

    sf.write(str(cp), best_wav, SR, subtype="PCM_16")
    cache["L17"] = sig
    cache["L17_selected_take"] = best_tk
    CACHE_META.write_text(json.dumps(cache, indent=2) + "\n")
    print(f"[GEN V4]   L17 winner=take{best_tk} ({best_wav.size / SR:.2f}s, score={best_sc:.1f})", flush=True)

    del model
    mx.clear_cache()
    gc.collect()
    return cp


# =============================================================================
# THUNDEROUS IMAX / CINEMA STEREO SFX ENGINE ("MENGGELEGAR")
# =============================================================================
def _bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return signal.sosfilt(signal.butter(order, [lo, hi], btype="bandpass", fs=SR, output="sos"), x)


def _lp(x: np.ndarray, fc: float, order: int = 2) -> np.ndarray:
    return signal.sosfilt(signal.butter(order, fc, btype="lowpass", fs=SR, output="sos"), x)


def _hp(x: np.ndarray, fc: float, order: int = 2) -> np.ndarray:
    return signal.sosfilt(signal.butter(order, fc, btype="highpass", fs=SR, output="sos"), x)


def _lim_stereo(st: np.ndarray, drive: float = 1.25, ceiling: float = 0.94) -> np.ndarray:
    """Punchy cinema bus glue + transparent ceiling limiter preserving maximum sub-bass weight."""
    y = np.tanh(st * drive) / math.tanh(drive)
    pk = float(np.max(np.abs(y)))
    if pk > ceiling:
        y *= ceiling / pk
    return y.astype(np.float32)


def sfx_v4_sass_swat() -> np.ndarray:
    """IMAX Stem 1: Massive 42 Hz emerald beam + high plasma crackle -> crisp whip-slap + cartoon boing ->
    SEISMIC 35 Hz detonation + metallic UFO hull tear + shimmering stereo firework rain!
    Aligned to V3 cues: 0.00s laser_fire, 0.45s sass_swat, 0.60s ufo_reflect_boom, clean tail <1.95s before sil1!"""
    dur = 2.25
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float64) / SR
    rngL = np.random.default_rng(4101)
    rngR = np.random.default_rng(4102)
    nL = rngL.normal(0, 1, n)
    nR = rngR.normal(0, 1, n)
    st = np.zeros((n, 2), dtype=np.float64)

    # 1) 0.00-0.46s: MASSIVE sub-bass emerald beam rumble (42 Hz + 84 Hz) + plasma turbine + high plasma crackle
    m1 = (t < 0.47).astype(np.float64)
    env_b = m1 * np.minimum(t / 0.035, 1.0) * np.where(t > 0.43, np.maximum(0.0, (0.47 - t) / 0.04), 1.0)
    sub_beam = (np.sin(2 * np.pi * 42.0 * t) * 0.78 + np.sin(2 * np.pi * 84.0 * t) * 0.34
                + np.sin(2 * np.pi * (150.0 + 520.0 * t) * t) * 0.24) * env_b
    # High stereo electrical plasma crackle
    arc_mod = (0.45 + 0.55 * np.maximum(0.0, np.sin(2 * np.pi * 38.0 * t + 0.7 * np.sin(2 * np.pi * 11 * t))))
    crackleL = _bp(nL, 2600, 11500) * arc_mod * env_b * 0.42
    crackleR = _bp(nR, 2600, 11500) * arc_mod * env_b * 0.42
    st[:, 0] += sub_beam + crackleL
    st[:, 1] += sub_beam + crackleR

    # 2) 0.45s: Crisp whip-slap + playful cartoon gyatt boing + golden deflect ping
    dt = np.maximum(0.0, t - 0.45)
    on_s = (t >= 0.45).astype(np.float64)
    # 3-layer whip-slap
    whipL = _bp(nL, 1400, 8800) * np.exp(-dt * 48.0) * on_s * 0.92
    whipR = _bp(nR, 1400, 8800) * np.exp(-dt * 48.0) * on_s * 0.92
    slap_body = np.sin(2 * np.pi * (320.0 * np.exp(-dt * 32.0) + 95.0) * dt) * np.exp(-dt * 26.0) * on_s * 0.65
    # Cartoon rubber gyatt boing
    boing_ph = 2 * np.pi * np.cumsum((180.0 + 115.0 * np.sin(2 * np.pi * 13.5 * dt) * np.exp(-dt * 4.0)) * on_s) / SR
    boing = np.sin(boing_ph) * np.exp(-dt * 7.5) * on_s * 0.52
    # Bright heart-aura ping
    ping = (np.sin(2 * np.pi * 1174.6 * dt) * 0.24 + np.sin(2 * np.pi * 1760.0 * dt) * 0.16) * np.exp(-dt * 11.0) * on_s
    st[:, 0] += whipL + slap_body + boing + ping
    st[:, 1] += whipR + slap_body + boing + ping * 0.92

    # 3) 0.60s: SEISMIC 35 Hz DETONATION + metallic UFO hull tear + shimmering stereo firework rain
    db = np.maximum(0.0, t - 0.60)
    on_b = (t >= 0.60).astype(np.float64)
    # Phase-integrated seismic sub drop: 175 Hz -> 35 Hz sustained core
    f_boom = (140.0 * np.exp(-db * 9.0) + 35.0) * on_b
    ph_boom = 2 * np.pi * np.cumsum(f_boom) / SR
    seismic = (np.sin(ph_boom) * 1.15 + 0.45 * np.sin(2 * ph_boom) * np.exp(-db * 2.5)) * np.exp(-db * 2.1) * on_b
    # Broadband chest-slam explosion roar (35-320 Hz)
    roarL = _bp(nL, 35, 320) * np.exp(-db * 2.4) * on_b * 1.25
    roarR = _bp(nR, 35, 320) * np.exp(-db * 2.4) * on_b * 1.25
    # Initial detonation crack transient
    det_crackL = _bp(nL, 600, 6500) * np.exp(-db * 32.0) * on_b * 0.95
    det_crackR = _bp(nR, 600, 6500) * np.exp(-db * 32.0) * on_b * 0.95

    # Metallic UFO hull tear (0.61s - 1.35s): FM steel groan + jagged crunch
    dt2 = np.maximum(0.0, t - 0.61)
    on_t = (t >= 0.61).astype(np.float64)
    fm_mod = 95.0 * np.sin(2 * np.pi * (42.0 + 85.0 * np.exp(-dt2 * 4.0)) * dt2)
    hullL = np.sin(2 * np.pi * (280.0 * np.exp(-dt2 * 1.6) + 120.0) * dt2 + fm_mod * 0.04) * np.exp(-dt2 * 4.2) * on_t * 0.34
    hullR = np.sin(2 * np.pi * (296.0 * np.exp(-dt2 * 1.7) + 128.0) * dt2 + fm_mod * 0.045) * np.exp(-dt2 * 4.2) * on_t * 0.34
    crunchL = _bp(nL, 800, 4600) * np.exp(-dt2 * 5.2) * on_t * 0.48
    crunchR = _bp(nR, 800, 4600) * np.exp(-dt2 * 5.2) * on_t * 0.48

    # Shimmering stereo firework rain (0.68s - 1.90s, tapering cleanly before sil1 at 1.80s!)
    df = np.maximum(0.0, t - 0.68)
    on_f = (t >= 0.68).astype(np.float64)
    spark_env = np.exp(-df * 2.9) * np.where(t > 1.72, np.maximum(0.0, (1.96 - t) / 0.24), 1.0) * on_f
    # Sparkle burst impulses
    p_L = (rngL.random(n) > 0.9965).astype(np.float64)
    p_R = (rngR.random(n) > 0.9965).astype(np.float64)
    fwL = _bp(p_L * rngL.normal(0, 1, n) * 14.0 + nL * 0.35, 3200, 12000) * spark_env * 0.55
    fwR = _bp(p_R * rngR.normal(0, 1, n) * 14.0 + nR * 0.35, 3200, 12000) * spark_env * 0.55
    # High crystalline chime scatter
    shimmer = (np.sin(2 * np.pi * 2637.0 * df) * 0.10 + np.sin(2 * np.pi * 3520.0 * df) * 0.08) * spark_env

    # Taper seismic & roar gracefully so sil1 at 1.80s is super clean
    tail_gate = np.where(t > 1.68, np.maximum(0.0, (1.96 - t) / 0.28), 1.0)
    st[:, 0] += (seismic + roarL + det_crackL + hullL + crunchL) * tail_gate + fwL + shimmer
    st[:, 1] += (seismic + roarR + det_crackR + hullR + crunchR) * tail_gate + fwR + shimmer * 0.9

    return _lim_stereo(st, drive=1.35, ceiling=0.96)


def sfx_v4_sandal_cork() -> np.ndarray:
    """IMAX Stem 2: Deep Black Hole gravity-well drone (38-60 Hz pulsing vacuum) -> blazing golden-eye SHING! ->
    whip-spinning Sandal Swallow -> MASSIVE sub-heavy THWOMP + resonant hollow cork POP + shockwave rumble!
    Aligned to V3 cues: 0.00s hip_pop_one_eye, 0.85s sandal_grab_fling, 1.67s sandal_cork_thwomp, clean tail <2.75s!"""
    dur = 2.85
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float64) / SR
    rngL = np.random.default_rng(4201)
    rngR = np.random.default_rng(4202)
    nL = rngL.normal(0, 1, n)
    nR = rngR.normal(0, 1, n)
    st = np.zeros((n, 2), dtype=np.float64)

    # 1) 0.00-1.67s: Deep Black Hole gravity-well drone (38-60 Hz pulsing vacuum), abruptly sucked shut at 1.67s!
    bh_on = (t < 1.68).astype(np.float64)
    bh_env = bh_on * np.minimum(t / 0.08, 1.0) * (0.72 + 0.28 * (t / 1.67)) * np.where(t > 1.64, np.maximum(0.0, (1.68 - t) / 0.04), 1.0)
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * (4.5 + 3.0 * t) * t)
    f_grav = 38.0 + 22.0 * (0.5 + 0.5 * np.sin(2 * np.pi * 1.8 * t))
    ph_g = 2 * np.pi * np.cumsum(f_grav) / SR
    grav_sub = (np.sin(ph_g) * 0.68 + 0.32 * np.sin(2 * ph_g + 0.4)) * lfo * bh_env
    # Stereo swirling vacuum wind
    vacL = _bp(nL, 140, 780) * (0.55 + 0.45 * np.sin(2 * np.pi * 2.8 * t)) * bh_env * 0.48
    vacR = _bp(nR, 140, 780) * (0.55 + 0.45 * np.cos(2 * np.pi * 2.8 * t)) * bh_env * 0.48
    st[:, 0] += grav_sub + vacL
    st[:, 1] += grav_sub + vacR

    # 2) 0.04s: Blazing golden-eye SHING! (bright anime golden blade flare)
    d0 = np.maximum(0.0, t - 0.04)
    on0 = (t >= 0.04).astype(np.float64)
    shing_harm = (np.sin(2 * np.pi * 1760.0 * d0) * 0.34
                  + np.sin(2 * np.pi * 2637.0 * d0) * 0.26
                  + np.sin(2 * np.pi * 3520.0 * d0) * 0.18
                  + np.sin(2 * np.pi * 5274.0 * d0) * 0.12) * np.exp(-d0 * 4.8) * on0
    shing_zingL = _bp(nL, 4200, 12500) * np.exp(-d0 * 14.0) * on0 * 0.42
    shing_zingR = _bp(nR, 4200, 12500) * np.exp(-d0 * 14.0) * on0 * 0.42
    st[:, 0] += shing_harm + shing_zingL
    st[:, 1] += shing_harm * 0.94 + shing_zingR

    # 3) 0.80-1.67s: Whip-spinning Sandal Swallow (stereo helicopter Doppler flip-flop!)
    dw = np.maximum(0.0, t - 0.80)
    onw = ((t >= 0.80) & (t < 1.68)).astype(np.float64)
    spin_rate = 9.0 + 4.5 * (dw / 0.87)
    spin_ph = 2 * np.pi * np.cumsum(spin_rate * onw) / SR
    panL = (0.55 + 0.45 * np.sin(spin_ph))
    panR = (0.55 - 0.45 * np.sin(spin_ph))
    whip_env = onw * np.minimum(dw / 0.06, 1.0) * (0.75 + 0.45 * (dw / 0.87))
    whipL = _bp(nL, 420, 3400) * panL * whip_env * 0.72
    whipR = _bp(nR, 420, 3400) * panR * whip_env * 0.72
    whip_slap = np.sin(2 * np.pi * (280.0 + 180.0 * dw) * dw) * np.maximum(0.0, np.sin(spin_ph)) ** 3 * whip_env * 0.26
    st[:, 0] += whipL + whip_slap * panL
    st[:, 1] += whipR + whip_slap * panR

    # 4) 1.67s: MASSIVE SUB-HEAVY THWOMP (Sandal physically corks Black Hole!)
    dc = np.maximum(0.0, t - 1.67)
    onc = (t >= 1.67).astype(np.float64)
    f_thw = (175.0 * np.exp(-dc * 16.0) + 38.0) * onc
    ph_thw = 2 * np.pi * np.cumsum(f_thw) / SR
    thwomp = (np.sin(ph_thw) * 1.15 + 0.40 * np.sin(2 * ph_thw)) * np.exp(-dc * 7.5) * onc
    thw_hitL = _bp(nL, 80, 900) * np.exp(-dc * 28.0) * onc * 0.85
    thw_hitR = _bp(nR, 80, 900) * np.exp(-dc * 28.0) * onc * 0.85
    st[:, 0] += thwomp + thw_hitL
    st[:, 1] += thwomp + thw_hitR

    # 5) 1.88s: Resonant hollow cork POP + deep shockwave rumble!
    dp = np.maximum(0.0, t - 1.88)
    onp = (t >= 1.88).astype(np.float64)
    # Iconic hollow rising-pitch cork POP!
    f_pop = (195.0 + 620.0 * (1.0 - np.exp(-dp * 42.0))) * onp
    ph_pop = 2 * np.pi * np.cumsum(f_pop) / SR
    cork_pop = (np.sin(ph_pop) * 0.95 + 0.35 * np.sin(2 * ph_pop)) * np.exp(-dp * 22.0) * onp
    pop_airL = _bp(nL, 900, 5200) * np.exp(-dp * 38.0) * onp * 0.65
    pop_airR = _bp(nR, 900, 5200) * np.exp(-dp * 38.0) * onp * 0.65
    # Deep implosion shockwave rumble (88 -> 32 Hz) tapering cleanly before sil2 at 2.72s!
    f_rum = (65.0 * np.exp(-dp * 5.0) + 32.0) * onp
    ph_rum = 2 * np.pi * np.cumsum(f_rum) / SR
    tail_gate = np.where(t > 2.52, np.maximum(0.0, (2.76 - t) / 0.24), 1.0)
    shock_rumble = np.sin(ph_rum) * np.exp(-dp * 2.2) * onp * 0.98 * tail_gate
    rum_noiseL = _bp(nL, 35, 240) * np.exp(-dp * 2.8) * onp * 0.95 * tail_gate
    rum_noiseR = _bp(nR, 35, 240) * np.exp(-dp * 2.8) * onp * 0.95 * tail_gate
    # Golden ember sparkle collapse
    embers = (np.sin(2 * np.pi * 2093.0 * dp) * 0.14 + np.sin(2 * np.pi * 3136.0 * dp) * 0.10) * np.exp(-dp * 3.8) * onp * tail_gate

    st[:, 0] += cork_pop + pop_airL + shock_rumble + rum_noiseL + embers
    st[:, 1] += cork_pop + pop_airR + shock_rumble + rum_noiseR + embers * 0.92

    return _lim_stereo(st, drive=1.35, ceiling=0.96)


def sfx_v4_time_freeze() -> np.ndarray:
    """IMAX Stem 3: Heavy orchestral dark BRAAM (46 Hz + 92 Hz + 138 Hz sawtooth brass swell) +
    thunderous bass clock-stop impact + crystalline time-shatter ring!"""
    dur = 2.80
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float64) / SR
    rngL = np.random.default_rng(4301)
    rngR = np.random.default_rng(4302)
    nL = rngL.normal(0, 1, n)
    nR = rngR.normal(0, 1, n)
    st = np.zeros((n, 2), dtype=np.float64)

    # 1) 0.00s: Thunderous bass clock-stop impact + crisp mechanical clock lock
    f_drop = 220.0 * np.exp(-t * 7.5) + 32.0
    ph_drop = 2 * np.pi * np.cumsum(f_drop) / SR
    bass_stop = np.sin(ph_drop) * np.exp(-t * 1.45) * 1.05
    slamL = _bp(nL, 40, 360) * np.exp(-t * 4.5) * 0.92
    slamR = _bp(nR, 40, 360) * np.exp(-t * 4.5) * 0.92
    # Sharp metallic clock-hand lock KLAK!
    clock_lock = (np.sin(2 * np.pi * 2450.0 * t) * 0.45 + np.sin(2 * np.pi * 4120.0 * t) * 0.28) * np.exp(-t * 62.0)
    clock_snapL = _bp(nL, 2200, 9500) * np.exp(-t * 75.0) * 0.60
    clock_snapR = _bp(nR, 2200, 9500) * np.exp(-t * 75.0) * 0.60

    # 2) 0.02-2.50s: Heavy orchestral dark BRAAM (46 Hz + 92 Hz + 138 Hz detuned stereo sawtooth brass swell!)
    def band_saw(freq, detune_ratio, n_harm=7):
        sig = np.zeros(n, dtype=np.float64)
        f0 = freq * detune_ratio
        for h in range(1, n_harm + 1):
            if f0 * h < 1400.0:
                sig += (1.0 / h) * np.sin(2 * np.pi * f0 * h * t)
        return sig

    braam_env = np.minimum(t / 0.14, 1.0) * np.exp(-np.maximum(0.0, t - 0.14) * 1.25)
    # Stereo detuned brass stack at 46, 92, 138 Hz
    bL = (band_saw(46.0, 0.997, 8) * 0.60 + band_saw(92.0, 1.003, 7) * 0.48 + band_saw(138.0, 0.996, 6) * 0.34)
    bR = (band_saw(46.0, 1.003, 8) * 0.60 + band_saw(92.0, 0.997, 7) * 0.48 + band_saw(138.0, 1.004, 6) * 0.34)
    # Warm brass filtering + saturation (keeps 1.5-3.8 kHz clear for L13 narrator!)
    bL = np.tanh(_lp(bL, 760.0, order=2) * 1.65) * braam_env * 0.68
    bR = np.tanh(_lp(bR, 760.0, order=2) * 1.65) * braam_env * 0.68

    # 3) 0.03-2.30s: Crystalline time-shatter ring (icy glass harmonics + micro-fracture sparkles)
    dt_c = np.maximum(0.0, t - 0.03)
    onc = (t >= 0.03).astype(np.float64)
    crystL = (np.sin(2 * np.pi * 1046.5 * dt_c) * 0.14 + np.sin(2 * np.pi * 1568.0 * dt_c) * 0.12
              + np.sin(2 * np.pi * 2349.3 * dt_c) * 0.10 + np.sin(2 * np.pi * 3136.0 * dt_c) * 0.08) * np.exp(-dt_c * 1.9) * onc
    crystR = (np.sin(2 * np.pi * 1049.0 * dt_c) * 0.14 + np.sin(2 * np.pi * 1564.5 * dt_c) * 0.12
              + np.sin(2 * np.pi * 2354.0 * dt_c) * 0.10 + np.sin(2 * np.pi * 3129.0 * dt_c) * 0.08) * np.exp(-dt_c * 1.9) * onc
    # Tiny glass-crackling ice crystals
    iceL = _bp((rngL.random(n) > 0.9975).astype(np.float64) * rngL.normal(0, 1, n) * 16.0, 4500, 13000) * np.exp(-dt_c * 3.0) * onc * 0.45
    iceR = _bp((rngR.random(n) > 0.9975).astype(np.float64) * rngR.normal(0, 1, n) * 16.0, 4500, 13000) * np.exp(-dt_c * 3.0) * onc * 0.45

    st[:, 0] += bass_stop + slamL + clock_lock + clock_snapL + bL + crystL + iceL
    st[:, 1] += bass_stop + slamR + clock_lock + clock_snapR + bR + crystR + iceR
    return _lim_stereo(st, drive=1.30, ceiling=0.95)


def sfx_v4_hip_snap_nuke() -> np.ndarray:
    """IMAX Stem 4: Razor-sharp crisp acoustic finger-snap in dead silence ->
    EARTH-SHATTERING 28-36 Hz NUCLEAR SUB-BASS SHOCKWAVE BOOM + stereo thunder crack +
    sweeping prismatic harmonic choir chord + comical distant star-twinkle DING!"""
    dur = 3.30
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float64) / SR
    rngL = np.random.default_rng(4401)
    rngR = np.random.default_rng(4402)
    nL = rngL.normal(0, 1, n)
    nR = rngR.normal(0, 1, n)
    st = np.zeros((n, 2), dtype=np.float64)

    # 1) 0.000-0.045s: Razor-sharp crisp acoustic finger-snap in dead silence (ZERO sub yet!)
    snap_crack = _bp(nL, 2100, 9600) * np.exp(-t * 140.0) * 1.35
    snap_body = np.sin(2 * np.pi * (1280.0 * np.exp(-t * 80.0) + 780.0) * t) * np.exp(-t * 115.0) * 0.72
    snap_airL = _bp(nL, 1600, 7200) * np.exp(-t * 55.0) * 0.32
    snap_airR = _bp(nR, 1600, 7200) * np.exp(-t * 55.0) * 0.32
    st[:, 0] += snap_crack + snap_body + snap_airL
    st[:, 1] += snap_crack + snap_body + snap_airR

    # 2) 0.048s: EARTH-SHATTERING 28-36 Hz NUCLEAR SUB-BASS SHOCKWAVE BOOM!
    db = np.maximum(0.0, t - 0.048)
    onb = (t >= 0.048).astype(np.float64)
    # Fast initial slam from 195 Hz straight down into oscillating 28-36 Hz seismic tectonic core!
    f_nuke = (163.0 * np.exp(-db * 11.0) + 32.0 + 4.0 * np.sin(2 * np.pi * 2.2 * db)) * onb
    ph_nuke = 2 * np.pi * np.cumsum(f_nuke) / SR
    nuke_sub = (np.sin(ph_nuke) * 1.45
                + 0.48 * np.sin(2 * ph_nuke) * np.exp(-db * 1.6)
                + 0.22 * np.sin(3 * ph_nuke) * np.exp(-db * 2.4)) * np.exp(-db * 0.92) * onb
    # Massive low-frequency shockwave air-blast (30-380 Hz)
    blastL = _bp(nL, 30, 380) * np.exp(-db * 1.45) * onb * 1.45
    blastR = _bp(nR, 30, 380) * np.exp(-db * 1.45) * onb * 1.45

    # 3) 0.052s: Stereo sky-splitting THUNDER CRACK (multi-tap wide rolling lightning claps!)
    thunderL = np.zeros(n, dtype=np.float64)
    thunderR = np.zeros(n, dtype=np.float64)
    taps = [(0.052, 1.15, 22.0, 1.0, 0.92),
            (0.125, 0.85, 16.0, 0.65, 1.0),
            (0.240, 0.72, 11.0, 1.0, 0.55),
            (0.390, 0.55, 7.5, 0.50, 0.95),
            (0.580, 0.42, 4.5, 0.85, 0.70)]
    for t_tap, amp, dec, gL, gR in taps:
        d_tap = np.maximum(0.0, t - t_tap)
        ont = (t >= t_tap).astype(np.float64)
        thunderL += _bp(nL, 550, 11000) * np.exp(-d_tap * dec) * ont * amp * gL
        thunderR += _bp(nR, 550, 11000) * np.exp(-d_tap * dec) * ont * amp * gR

    # 4) 0.09-2.55s: Sweeping prismatic harmonic choir chord (radiant Cmaj9 heavenly bloom!)
    dc = np.maximum(0.0, t - 0.09)
    onc = (t >= 0.09).astype(np.float64)
    choir_env = onc * np.minimum(dc / 0.18, 1.0) * np.exp(-np.maximum(0.0, dc - 0.25) * 1.35)
    chord_freqs = [261.63, 392.00, 493.88, 587.33, 659.25, 987.77]
    choirL = np.zeros(n, dtype=np.float64)
    choirR = np.zeros(n, dtype=np.float64)
    for idx, cf in enumerate(chord_freqs):
        w = 0.16 / (1.0 + 0.14 * idx)
        vib = 1.0 + 0.003 * np.sin(2 * np.pi * (4.8 + 0.3 * idx) * dc)
        phL = 2 * np.pi * np.cumsum(cf * 0.997 * vib * onc) / SR
        phR = 2 * np.pi * np.cumsum(cf * 1.003 * vib * onc) / SR
        choirL += (np.sin(phL) + 0.25 * np.sin(2 * phL)) * w
        choirR += (np.sin(phR) + 0.25 * np.sin(2 * phR)) * w
    # Prismatic airy breath shimmer on top of choir
    choir_airL = _bp(nL, 1800, 6800) * choir_env * 0.16
    choir_airR = _bp(nR, 1800, 6800) * choir_env * 0.16
    choirL = choirL * choir_env + choir_airL
    choirR = choirR * choir_env + choir_airR

    # 5) 0.72-2.20s: Titan spinning into deep space Doppler whoosh
    dw = np.maximum(0.0, t - 0.72)
    onw = (t >= 0.72).astype(np.float64)
    f_wh = (1400.0 * np.exp(-dw * 1.35) + 220.0) * onw
    ph_wh = 2 * np.pi * np.cumsum(f_wh) / SR
    whoosh_tone = np.sin(ph_wh) * np.exp(-dw * 2.1) * onw * 0.16
    whooshL = _bp(nL, 380, 3400) * np.exp(-dw * 2.2) * onw * 0.42 * np.clip(1.0 - dw * 0.35, 0.2, 1.0)
    whooshR = _bp(nR, 380, 3400) * np.exp(-dw * 2.2) * onw * 0.42 * np.clip(0.4 + dw * 0.45, 0.2, 1.0)

    # 6) 2.15s: Comical distant star-twinkle DING!
    dd = np.maximum(0.0, t - 2.15)
    ond = (t >= 2.15).astype(np.float64)
    dingL = (np.sin(2 * np.pi * 2637.0 * dd) * 0.34 + np.sin(2 * np.pi * 3951.1 * dd) * 0.20 + np.sin(2 * np.pi * 5274.0 * dd) * 0.12) * np.exp(-dd * 3.8) * ond
    dingR = (np.sin(2 * np.pi * 2641.0 * dd) * 0.34 + np.sin(2 * np.pi * 3947.0 * dd) * 0.20 + np.sin(2 * np.pi * 5279.0 * dd) * 0.12) * np.exp(-dd * 3.8) * ond

    # Clean fade-out by 3.25s so cut to Alien Commander surrender is crisp
    end_gate = np.where(t > 2.95, np.maximum(0.0, (3.25 - t) / 0.30), 1.0)
    st[:, 0] += (nuke_sub + blastL + thunderL + choirL + whoosh_tone + whooshL + dingL) * end_gate
    st[:, 1] += (nuke_sub + blastR + thunderR + choirR + whoosh_tone + whooshR + dingR) * end_gate

    return _lim_stereo(st, drive=1.40, ceiling=0.98)


def place_mono(buf: np.ndarray, mono: np.ndarray, t0: float, gain: float = 1.0, pan: float = 0.0):
    i0 = max(0, int(round(t0 * SR)))
    i1 = min(buf.shape[0], i0 + mono.size)
    if i1 <= i0:
        return
    seg = mono[:i1 - i0] * gain
    gl = math.sqrt(max(0.0, 0.5 * (1.0 - pan))) * 1.414
    gr = math.sqrt(max(0.0, 0.5 * (1.0 + pan))) * 1.414
    buf[i0:i1, 0] += seg * gl
    buf[i0:i1, 1] += seg * gr


def place_stereo(buf: np.ndarray, st_clip: np.ndarray, t0: float, gain: float = 1.0):
    i0 = max(0, int(round(t0 * SR)))
    i1 = min(buf.shape[0], i0 + st_clip.shape[0])
    if i1 <= i0:
        return
    buf[i0:i1, :] += st_clip[:i1 - i0, :] * gain


def synth_cosmic_jomok_beat(total_s: float, silence_windows: list[tuple[float, float]], climax_start: float) -> np.ndarray:
    """128 BPM Groovy Cosmic Jomok Synth-Phonk / Bass-House with silky silence drops."""
    n = int(round(total_s * SR))
    st = np.zeros((n, 2), dtype=np.float64)
    rng = np.random.default_rng(128)
    breeze = signal.sosfilt(signal.butter(2, [110, 760], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * 0.011
    st[:, 0] += breeze
    st[:, 1] += breeze

    step_s = BEAT_S / 4.0
    bass_notes = [55.0, 55.0, 0, 61.74,  55.0, 0, 73.42, 65.41,
                  55.0, 55.0, 0, 82.41,  73.42, 0, 61.74, 55.0]
    lead_notes = [220.0, 0, 246.94, 220.0, 0, 293.66, 261.63, 0,
                  220.0, 0, 329.63, 293.66, 246.94, 0, 220.0, 0]

    cur = 0.0
    step = 0
    while cur < total_s - 0.08:
        in_sil = any(s0 <= cur <= s1 for s0, s1 in silence_windows)
        if not in_sil:
            i0 = int(cur * SR)
            if step % 4 == 0:
                kn = min(int(SR * 0.22), n - i0)
                kt = np.arange(kn) / SR
                kick = (np.sin(2 * np.pi * np.cumsum(170 * np.exp(-kt * 36) + 46) / SR) * np.exp(-kt * 12.0)
                        + np.sin(2 * np.pi * 1950 * kt) * np.exp(-kt * 180) * 0.20) * 0.54
                st[i0:i0 + kn, 0] += kick
                st[i0:i0 + kn, 1] += kick
            if step % 8 == 4:
                cn = min(int(SR * 0.15), n - i0)
                ct = np.arange(cn) / SR
                clap = signal.sosfilt(signal.butter(2, [950, 4800], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, cn)) * np.exp(-ct * 25) * 0.28
                st[i0:i0 + cn, 0] += clap
                st[i0:i0 + cn, 1] += clap * 0.96
            if step % 2 == 1:
                hn = min(int(SR * 0.05), n - i0)
                ht = np.arange(hn) / SR
                hat = signal.sosfilt(signal.butter(2, [6800, 12500], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, hn)) * np.exp(-ht * 68) * 0.12
                st[i0:i0 + hn, 0] += hat
                st[i0:i0 + hn, 1] += hat
            bn = bass_notes[step % 16]
            if bn > 0:
                sn = min(int(step_s * 1.80 * SR), n - i0)
                tt = np.arange(sn) / SR
                env = np.minimum(tt / 0.008, 1.0) * np.exp(-tt * 3.9)
                sub = np.tanh((np.sin(2 * np.pi * bn * tt) + 0.32 * np.sin(4 * np.pi * bn * tt)) * 1.6) * env * 0.30
                st[i0:i0 + sn, 0] += sub
                st[i0:i0 + sn, 1] += sub
            ln = lead_notes[step % 16]
            if ln > 0 and cur >= 4.5:
                sn = min(int(step_s * 1.60 * SR), n - i0)
                tt = np.arange(sn) / SR
                glide = ln * (1.0 - 0.08 * np.exp(-tt * 28.0) - 0.06 * (tt / (step_s * 1.60)) ** 2)
                ph = 2 * np.pi * np.cumsum(glide) / SR
                sawL = np.tanh((np.sin(ph) + 0.42 * np.sin(2 * ph) + 0.22 * np.sin(3 * ph * 1.004)) * 1.65)
                sawR = np.tanh((np.sin(ph * 1.003) + 0.42 * np.sin(2 * ph * 0.997) + 0.22 * np.sin(3 * ph)) * 1.65)
                env = np.minimum(tt / 0.012, 1.0) * np.exp(-tt * 5.2) * (0.18 if cur < climax_start else 0.24)
                st[i0:i0 + sn, 0] += sawL * env
                st[i0:i0 + sn, 1] += sawR * env
        cur += step_s
        step += 1

    for s0, s1 in silence_windows:
        a, b = int(s0 * SR), int(s1 * SR)
        r = int(0.07 * SR)
        if a + r < n:
            st[a:a + r] *= np.linspace(1, 0, r)[:, None]
        if a + r < b and b < n:
            st[a + r:b] = breeze[a + r:b, None] * 0.85
        if b + r < n:
            st[b:b + r] *= np.linspace(0, 1, r)[:, None]
    return st.astype(np.float32)


def main():
    contract = json.loads(BIBLE_JSON.read_text())
    sync_v3_reusable_assets()
    synth_only_l17_v4()

    # Load all 18 voices (L01..L16, L18 reused from V3; L17 brand-new V4 surrender!)
    voices = {}
    for ln in contract["lines"]:
        lid = ln["id"]
        spec = dict(ln)
        if lid == "L17":
            spec.update(L17_V4_OVERRIDE)
        wav, sr = sf.read(str(CLIPS_DIR / f"{lid}.wav"), dtype="float32")
        if wav.ndim > 1:
            wav = wav.mean(axis=1)
        voices[lid] = {
            "wav": wav,
            "duration": float(wav.size) / SR,
            "spec": spec,
        }
        print(f"[READY V4] {lid} ({spec['speaker']} | lipsync={spec['mouth_lipsync_char']}): {wav.size / SR:.2f}s | \"{spec['tts_text']}\"", flush=True)

    # Render all 4 thunderous stereo IMAX SFX stems
    st_swat = sfx_v4_sass_swat()
    sf.write(str(STEMS_DIR / "sfx_v4_sass_swat.wav"), st_swat, SR, subtype="PCM_16")
    st_cork = sfx_v4_sandal_cork()
    sf.write(str(STEMS_DIR / "sfx_v4_sandal_cork.wav"), st_cork, SR, subtype="PCM_16")
    st_frz = sfx_v4_time_freeze()
    sf.write(str(STEMS_DIR / "sfx_v4_time_freeze.wav"), st_frz, SR, subtype="PCM_16")
    st_snap = sfx_v4_hip_snap_nuke()
    sf.write(str(STEMS_DIR / "sfx_v4_hip_snap_nuke.wav"), st_snap, SR, subtype="PCM_16")
    print("[SFX V4]   Generated all 4 thunderous stereo IMAX stems -> stems/sfx_v4_*.wav", flush=True)

    # Assemble tight, zero-overlap timeline strictly honoring actual spoken durations!
    ev = []
    cur = 0.22

    def add(lid: str, gap: float = 0.0):
        nonlocal cur
        cur += gap
        it = voices[lid]
        sp = it["spec"]
        s, e = round(cur, 3), round(cur + it["duration"], 3)
        cur = e
        rec = {
            "id": lid,
            "speaker": sp["speaker"],
            "mouth_lipsync_char": sp["mouth_lipsync_char"],
            "subtitle_style_key": sp["subtitle_style_key"],
            "start": s,
            "end": e,
            "pan": sp["pan"],
            "sub": sp["subtitle_display"],
        }
        ev.append(rec)
        return rec

    # ACT 0: HOOK
    l01 = add("L01", 0.0)
    l02 = add("L02", 0.22)
    t_ufo_in = round(l02["end"] + 0.32, 3)

    # ACT 1: ALIEN UFO ARMADA & SASSY BACKHAND SWAT
    cur = t_ufo_in + 0.28
    l03 = add("L03", 0.0)
    l04 = add("L04", 0.18)
    l05 = add("L05", 0.18)
    l06 = add("L06", 0.18)
    t_laser = round(l06["end"] + 0.25, 3)
    t_swat = round(t_laser + 0.45, 3)
    t_ufo_boom = round(t_swat + 0.15, 3)
    t_sil1_s = round(t_swat + 1.35, 3)
    cur = t_sil1_s + 0.20
    l07 = add("L07", 0.0)
    t_sil1_e = round(l07["end"] + 0.20, 3)

    # ACT 2: GARGANTUA BLACK HOLE + DEDI POLE CLING + 3D SANDAL SWALLOW CORK!
    cur = t_sil1_e + 0.18
    l08 = add("L08", 0.0)
    l09 = add("L09", 0.20)
    t_bh_rip = round(l09["start"] + 0.30, 3)
    l10 = add("L10", 0.22)
    t_pole_start = round(l10["start"] - 0.15, 3)
    t_one_eye = round(l10["end"] + 0.25, 3)
    t_sandal_fling = round(t_one_eye + 0.85, 3)
    t_sandal_cork = round(t_sandal_fling + 0.82, 3)
    t_sil2_s = round(t_sandal_cork + 1.05, 3)
    cur = t_sil2_s + 0.20
    l11 = add("L11", 0.0)
    t_sil2_e = round(l11["end"] + 0.20, 3)
    cur = t_sil2_e + 0.16
    l12 = add("L12", 0.0)

    # ACT 3: COSMIC MECHA-TITAN TIME FREEZE -> STAND -> GOYANG DIKIT -> HIP SNAP NUKE!
    t_time_freeze = round(l12["end"] + 0.32, 3)
    cur = t_time_freeze + 0.12
    l13 = add("L13", 0.0)
    l14 = add("L14", 0.28)
    t_stand_start = round(l14["end"] + 0.24, 3)
    cur = t_stand_start + 0.06
    l15 = add("L15", 0.0)
    t_sway_start = round(l15["end"] + 0.18, 3)
    cur = t_sway_start
    l16 = add("L16", 0.0)
    t_sil3_s = round(l16["end"] + 0.14, 3)
    t_snap = round(t_sil3_s + 0.72, 3)
    t_sil3_e = round(t_snap + 0.14, 3)
    t_prismatic_end = round(t_snap + 3.15, 3)

    # ACT 4: ALIEN COMMANDER ROOFTOP PARAPET SURRENDER & SEAMLESS LOOP
    t_surrender = round(t_prismatic_end + 0.18, 3)
    cur = t_surrender + 0.08
    l17 = add("L17", 0.0)  # "Ampun Bang Asep! Kita salah alamat! Lanjut bobo cantiknya, Bang!"
    t_loop_bridge = round(l17["end"] + 0.30, 3)
    cur = t_loop_bridge
    l18 = add("L18", 0.0)  # "Dan itulah alasannya."
    total_s = round(l18["end"] + 0.22, 3)

    # Keep silence during nuclear shockwave impact (t_sil3_s..t_snap+0.95) so 28-36 Hz nuke owns the entire sub!
    sil_wins = [
        (t_sil1_s, t_sil1_e),
        (t_sil2_s, t_sil2_e),
        (t_sil3_s, round(t_snap + 0.95, 3)),
        (t_surrender - 0.12, total_s),
    ]
    beat = synth_cosmic_jomok_beat(total_s, sil_wins, climax_start=round(t_snap + 0.95, 3))
    sf.write(str(STEMS_DIR / "cosmic_jomok_beat_128bpm.wav"), beat, SR, subtype="PCM_16")

    n = int(round(total_s * SR))
    dlg = np.zeros((n, 2), dtype=np.float32)
    sfx = np.zeros((n, 2), dtype=np.float32)
    char_tracks = {k: np.zeros(n, dtype=np.float32) for k in ("asep", "dedi", "alien_cmd", "titan", "radio")}

    for rec in ev:
        w = voices[rec["id"]]["wav"]
        place_mono(dlg, w, rec["start"], 1.0, rec["pan"])
        i0 = max(0, int(round(rec["start"] * SR)))
        i1 = min(n, i0 + w.size)
        if i1 > i0 and rec["mouth_lipsync_char"] in char_tracks:
            # L17 now cleanly routes into alien_cmd (on-camera rooftop surrender mouth lip-sync!)
            char_tracks[rec["mouth_lipsync_char"]][i0:i1] += w[:i1 - i0]

    # Place all 4 thunderous stereo IMAX SFX stems at punchy cinema levels
    place_stereo(sfx, st_swat, t_laser, 1.08)
    place_stereo(sfx, st_cork, t_one_eye, 1.06)
    place_stereo(sfx, st_frz, t_time_freeze, 0.96)
    place_stereo(sfx, st_snap, t_snap, 1.18)

    # Dual smooth ducking: carve beat for BOTH dialogue AND thunderous SFX peaks!
    v_env = np.abs(dlg[:, 0]) + np.abs(dlg[:, 1])
    s_env = np.abs(sfx[:, 0]) + np.abs(sfx[:, 1])
    k = np.ones(int(SR * 0.10), dtype=np.float32) / int(SR * 0.10)
    v_mask = np.convolve(np.where(np.convolve(v_env, k, mode="same") > 0.012, 1.0, 0.0).astype(np.float32), k, mode="same")
    s_mask = np.convolve(np.where(np.convolve(s_env, k, mode="same") > 0.14, 1.0, 0.0).astype(np.float32), k, mode="same")

    mid_sos = signal.butter(2, [1200, 3800], btype="bandpass", fs=SR, output="sos")
    beat_mid = np.column_stack([signal.sosfilt(mid_sos, beat[:, 0]), signal.sosfilt(mid_sos, beat[:, 1])])
    beat_ducked = (beat - beat_mid * (0.46 * v_mask[:, None])) * (1.0 - 0.44 * v_mask[:, None]) * (1.0 - 0.55 * s_mask[:, None])

    # Gentle midrange pocket on SFX ONLY when dialogue overlaps (e.g. L13 over BRAAM tail) so voice stays 100% crisp
    sfx_mid = np.column_stack([signal.sosfilt(mid_sos, sfx[:, 0]), signal.sosfilt(mid_sos, sfx[:, 1])])
    sfx_mix = sfx - sfx_mid * (0.35 * v_mask[:, None])

    pre = dlg * 1.12 + sfx_mix * 1.04 + beat_ducked * 0.76
    # Gentle soft-knee bus ceiling so thunderous sub peaks stay punchy before EBU R128 loudnorm
    pk = float(np.max(np.abs(pre)))
    if pk > 0.95:
        pre *= 0.92 / pk

    tmp = AUDIO_DIR / "aura_v4_pre.wav"
    master = AUDIO_DIR / "Aura_V4_Asep_master.wav"
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ff = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ff, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{"):r1.stderr.rfind("}") + 1])
    ln_f = (f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true")
    subprocess.run([ff, "-y", "-i", str(tmp), "-af", ln_f, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master)],
                   capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)

    # Verify final integrated loudness
    r2 = subprocess.run([ff, "-y", "-i", str(master), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True, check=True)
    st2 = json.loads(r2.stderr[r2.stderr.rfind("{"):r2.stderr.rfind("}") + 1])
    print(f"[LOUDNORM] Verified: I={st2['input_i']} LUFS, TP={st2['input_tp']} dBTP, LRA={st2['input_lra']} LU", flush=True)

    # Export 24 fps per-frame normalized mouth-open CSV (lipsync_aura_v4.csv)
    tf = int(round(total_s * FPS))
    spf = SR // FPS
    raw_curves = {}
    for ck, trk in char_tracks.items():
        vals = np.zeros(tf, dtype=np.float32)
        for fr in range(tf):
            seg = trk[fr * spf:(fr + 1) * spf]
            vals[fr] = float(np.sqrt(np.mean(seg ** 2) + 1e-12)) if seg.size else 0.0
        p92 = float(np.percentile(vals[vals > 0.008], 92)) if np.any(vals > 0.008) else 0.15
        vals = np.clip((vals - 0.008) / max(p92, 0.05), 0.0, 1.0)
        vals = np.convolve(vals, [0.2, 0.6, 0.2], mode="same")
        raw_curves[ck] = vals

    csv_path = AUDIO_DIR / "lipsync_aura_v4.csv"
    with csv_path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["frame", "asep", "dedi", "alien_cmd", "titan", "radio"])
        for fr in range(tf):
            w.writerow([fr] + [f"{raw_curves[ck][fr]:.4f}" for ck in ("asep", "dedi", "alien_cmd", "titan", "radio")])

    beats = {
        "hook_start": 0.0, "ufo_in": t_ufo_in,
        "l03_s": l03["start"], "l03_e": l03["end"],
        "l04_s": l04["start"], "l04_e": l04["end"],
        "l05_s": l05["start"], "l05_e": l05["end"],
        "l06_s": l06["start"], "l06_e": l06["end"],
        "laser_fire": t_laser, "sass_swat": t_swat, "ufo_reflect_boom": t_ufo_boom,
        "sil1_start": t_sil1_s, "sil1_end": t_sil1_e,
        "l08_s": l08["start"], "l09_s": l09["start"],
        "blackhole_rip": t_bh_rip, "dedi_pole_cling_start": t_pole_start,
        "l10_s": l10["start"], "l10_e": l10["end"],
        "hip_pop_one_eye": t_one_eye, "sandal_grab_fling": t_sandal_fling, "sandal_cork_thwomp": t_sandal_cork,
        "sil2_start": t_sil2_s, "sil2_end": t_sil2_e,
        "l11_s": l11["start"], "l11_e": l11["end"], "l12_s": l12["start"], "l12_e": l12["end"],
        "time_freeze": t_time_freeze, "l13_s": l13["start"], "l14_s": l14["start"], "l14_e": l14["end"],
        "asep_stand_start": t_stand_start, "jomok_mini_sway_start": t_sway_start,
        "sil3_start": t_sil3_s, "jomok_hip_snap": t_snap, "prismatic_end": t_prismatic_end,
        "radio_tag": t_surrender, "alien_surrender_peek": t_surrender,
        "l17_s": l17["start"], "l17_e": l17["end"],
        "loop_bridge": t_loop_bridge, "loop_end": total_s,
    }
    tl = {
        "title": "ASEP: AURA JOMOK ATAP LANGIT (V4)",
        "fps": FPS, "bpm": BPM, "total_duration": total_s, "total_frames_24fps": tf,
        "beats": beats, "lines": ev,
    }
    (AUDIO_DIR / "timeline_aura_v4.json").write_text(json.dumps(tl, indent=2, ensure_ascii=False) + "\n")
    print(f"\n[MASTER V4] {master.name} ({total_s:.3f}s | {tf}f @24fps | -15.0 LUFS | lipsync_aura_v4.csv ready)", flush=True)


if __name__ == "__main__":
    main()
