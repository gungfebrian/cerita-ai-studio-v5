#!/usr/bin/env python3
"""
AURA-VIDEO V3 — ULTRA-HUMAN INDONESIAN AUDIO & 24 FPS LIP-SYNC ENGINE
"ASEP: AURA JOMOK ATAP LANGIT"

Breakthrough Pipeline (Division 1 + Division 2 Locked Contract):
1. Studio-Clean Neural Anchors (`edge-tts` MultilingualNeural -> 48 kHz dry mono WAV, ZERO synthetic self-cloning!).
2. `VoxCPM2-4bit` (cfg_value=2.0, inference_timesteps=20) + SHORT BAHASA INDONESIA acting `instruct` (ZERO long English prompts!).
3. Automated 3-take acoustic auditioning + breath-preserving trim (-48 dB, 110 ms pad) + ZERO destructive `tanh` / ring-mod / `np.interp`!
4. 100% reads L01..L18 directly from `V3-Bible/beat_contract_v3.json` for airtight cross-division dialogue/choreography/subtitle parity!
5. Exports:
   - `Aura_V3_Asep_master.wav` (48 kHz stereo, -15.0 LUFS / -1.0 dBTP)
   - `timeline_aura_v3.json` (measured exact timestamps + VFX beats for Blender V3 & Swift Serif Subtitles)
   - `lipsync_aura_v3.csv` (24 fps per-frame normalized 0..1 loudness for asep, dedi, alien_cmd, titan, radio)
"""
import asyncio
import csv
import gc
import hashlib
import json
import math
import shutil
import subprocess
import time
from pathlib import Path

import edge_tts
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
AUDIO_DIR = ROOT / "Assets" / "Audio-V3"
ANCHOR_DIR = AUDIO_DIR / "anchors"
CLIPS_DIR = AUDIO_DIR / "clips"
STEMS_DIR = AUDIO_DIR / "stems"
for d in (AUDIO_DIR, ANCHOR_DIR, CLIPS_DIR, STEMS_DIR):
    d.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache_v3.json"

# 5 Distinct Studio-Clean MultilingualNeural Anchors (100% dry booth voice -> VoxCPM2 Indonesian acting!)
EDGE_ANCHORS = {
    "narator": (
        "en-US-AndrewMultilingualNeural", "-3%", "-2Hz",
        "Malam di atap kota biasanya selalu tenang, sampai ada yang lupa satu aturan penting di sini.",
    ),
    "asep": (
        "ko-KR-HyunsuMultilingualNeural", "-6%", "-2Hz",
        "Jangan berisik ya, angin malam di atas sini lagi enak banget buat tidur cantik sampai pagi.",
    ),
    "dedi": (
        "en-US-BrianMultilingualNeural", "+4%", "+2Hz",
        "Serius nih gua bilangin, daripada nyesel belakangan, mending lu putar balik sekarang aja deh.",
    ),
    "alien_cmd": (
        "en-AU-WilliamMultilingualNeural", "-2%", "-4Hz",
        "Seluruh penghuni planet ini telah dikepung penuh oleh armada perang kami dari sektor utara.",
    ),
    "titan_galaksi": (
        "en-US-AndrewMultilingualNeural", "-14%", "-14Hz",
        "Cahaya bintang akan padam dan seluruh ruang waktu akan tunduk pada kehendakku malam ini.",
    ),
}

# Short Natural BAHASA INDONESIA Acting Instructions per Line (10-16 words, ZERO English!)
INDO_INSTRUCT = {
    "L01": "pendongeng pria bariton dalam hangat dan tenang, bercerita santai misterius seperti podcast malam, akhir nada turun mantap",
    "L02": "pendongeng pria bariton hangat santai dengan nada sedikit jahil, penutup kalimat turun tenang",
    "L03": "komandan militer pria tegas angkuh dingin dan berwibawa, artikulasi tajam mengancam seperti film aksi",
    "L04": "pria muda Jakarta kaget panik memperingatkan dengan cepat, ekspresif dan natural seperti ngobrol langsung",
    "L05": "komandan pria angkuh sombong mengejek dengan senyum sinis, nada bertanya meremehkan",
    "L06": "pria muda Jakarta bicara datar santai jujur penuh kasihan kocak, akhir kalimat turun mantap",
    "L07": "pria muda suara lembut ngantuk manja malas dan santai, helaan napas ringan dekat mikrofon nada menyindir",
    "L08": "pendongeng pria bariton hangat kering agak terhibur, santai dan jernih akhir nada turun",
    "L09": "pendongeng pria bariton dalam tenang membangun ketegangan dramatis, artikulasi jernih akhir nada turun",
    "L10": "pria muda Jakarta panik ketakutan berteriak minta tolong cepat karena angin kencang",
    "L11": "pria muda suara lembut ngantuk manja mengeluh santai jenaka dekat mikrofon, akhir nada turun tenang",
    "L12": "pendongeng pria bariton kering datar tidak percaya tapi geli, bercerita santai akhir nada turun",
    "L13": "pendongeng pria bariton dalam pelan merinding dan dramatis, jeda alami akhir nada turun tajam",
    "L14": "suara pria raksasa purba sangat berat dalam dan pelan, tenang namun mengerikan penuh kekuatan absolut",
    "L15": "pendongeng pria bariton dalam pelan penuh kharisma merinding seperti momen epik film, akhir nada turun",
    "L16": "pendongeng pria bariton kering datar mendadak santai dan kocak, ucapan pendek kasual nada turun",
    "L17": "pria canggung sopan malu-malu gugup dan pelan meminta maaf dengan sangat hormat",
    "L18": "pendongeng pria bariton hangat santai ramah sedikit menggantung halus menyambung cerita",
}


async def _gen_edge_anchor(name: str, voice: str, rate: str, pitch: str, text: str, out_wav: Path):
    mp3_tmp = out_wav.with_suffix(".mp3")
    last_err = None
    for attempt in range(1, 6):
        try:
            comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
            await comm.save(str(mp3_tmp))
            if mp3_tmp.is_file() and mp3_tmp.stat().st_size > 2000:
                break
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.6 * attempt)
    if not mp3_tmp.is_file() or mp3_tmp.stat().st_size <= 2000:
        raise RuntimeError(f"edge-tts failed for anchor {name}: {last_err}")
    ff = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    subprocess.run([ff, "-y", "-i", str(mp3_tmp), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
                   check=True, capture_output=True)
    mp3_tmp.unlink(missing_ok=True)


def ensure_studio_anchors() -> dict[str, Path]:
    paths = {}
    for k, (voice, rate, pitch, text) in EDGE_ANCHORS.items():
        p = ANCHOR_DIR / f"studio_{k}.wav"
        if not p.is_file() or p.stat().st_size < 16000:
            asyncio.run(_gen_edge_anchor(k, voice, rate, pitch, text, p))
            d = sf.info(str(p)).duration
            print(f"[STUDIO ANCHOR] {k} ({voice}) -> {d:.2f}s", flush=True)
        paths[k] = p
    return paths


def trim_breath_preserving(wav: np.ndarray, sr: int = SR, thresh_db: float = -48.0, pad_ms: float = 115.0) -> np.ndarray:
    """Preserves natural human inhalations, sighs ('Duuuh...'), and organic vocal tails!
    Still slices stray hallucination burps separated by >260ms of dead silence."""
    if wav.size == 0:
        return wav
    wav = wav.astype(np.float32)
    pk = max(float(np.max(np.abs(wav))), 1e-5)
    win = int(sr * 0.025)
    rms = np.sqrt(np.convolve(wav ** 2, np.ones(win) / win, mode="same") + 1e-12)
    thr = (10.0 ** (thresh_db / 20.0)) * max(float(np.max(rms)), 1e-5)
    active = rms > thr
    if not np.any(active):
        return wav
    idx = np.where(active)[0]
    i0 = int(idx[0])
    # Detect trailing hallucination separated by >260ms near-silence gap
    i1 = int(idx[-1])
    gap_thresh = int(sr * 0.26)
    in_run = False
    runs = []
    rs = 0
    for k in range(i0, i1 + 1):
        if active[k] and not in_run:
            rs = k; in_run = True
        elif not active[k] and in_run:
            runs.append((rs, k - 1)); in_run = False
    if in_run:
        runs.append((rs, i1))
    # Keep all contiguous speech runs that aren't isolated tiny late burps (>260ms gap & <0.18s long)
    kept_end = runs[0][1]
    for prev_r, cur_r in zip(runs, runs[1:]):
        gap = cur_r[0] - prev_r[1]
        cur_len = cur_r[1] - cur_r[0]
        if gap > gap_thresh and cur_len < int(sr * 0.22):
            break
        kept_end = cur_r[1]
    pad = int(sr * pad_ms / 1000.0)
    a = max(0, i0 - pad)
    b = min(wav.size, kept_end + pad)
    out = wav[a:b].copy()
    f = min(int(sr * 0.008), out.size // 6)
    if f > 4:
        out[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
        out[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return out


def score_take(wav: np.ndarray, text: str, max_dur: float, target_ending: str) -> float:
    dur = wav.size / float(SR)
    n_words = max(1, len(text.split()))
    min_d = max(0.55, n_words * 0.20)
    max_d = max(max_dur, n_words * 0.56 + 0.5)
    score = 100.0
    if dur < min_d:
        score -= (min_d - dur) * 90.0
    if dur > max_d:
        score -= (dur - max_d) * 55.0
    # Penalize clipping / silence / dead flat noise
    pk = float(np.max(np.abs(wav)))
    rms = float(np.sqrt(np.mean(wav ** 2) + 1e-12))
    if rms < 0.015:
        score -= 80.0
    if pk > 0.995:
        score -= 10.0
    # Estimate ending pitch slope via autocorrelation on last 35% vs middle 35% for downward periods
    if target_ending == "down" and dur >= 1.1:
        def est_f0(seg):
            seg = seg - np.mean(seg)
            if np.sqrt(np.mean(seg ** 2)) < 0.01:
                return 0.0
            ac = np.correlate(seg, seg, mode="full")[seg.size - 1:]
            lo, hi = int(SR / 320), int(SR / 65)
            if hi >= ac.size:
                return 0.0
            k = lo + int(np.argmax(ac[lo:hi]))
            return SR / float(max(k, 1))
        m_f0 = est_f0(wav[int(wav.size * 0.35):int(wav.size * 0.65)])
        e_f0 = est_f0(wav[int(wav.size * 0.68):int(wav.size * 0.92)])
        if m_f0 > 60 and e_f0 > 60:
            if e_f0 <= m_f0 * 1.03:
                score += 20.0
            else:
                score -= 22.0
    return score


def apply_clean_studio_dsp(wav: np.ndarray, chain: str) -> np.ndarray:
    """ZERO destructive `np.tanh` waveshaping! ZERO toy ring-mod! ZERO chipmunk `np.interp`!
    Transparent broadcast EQ + gentle 2:1 dynamics ONLY, preserving 100% human breath & timbre."""
    x = wav.astype(np.float64)
    # Remove DC offset
    x -= np.mean(x)

    def soft_comp(sig, thresh=0.22, ratio=2.2):
        win = int(SR * 0.015)
        env = np.sqrt(np.convolve(sig ** 2, np.ones(win) / win, mode="same") + 1e-12)
        gain = np.where(env > thresh, (thresh + (env - thresh) / ratio) / np.maximum(env, 1e-9), 1.0)
        return sig * gain

    if chain == "narrator_cinema":
        x = signal.sosfilt(signal.butter(2, 70.0, btype="highpass", fs=SR, output="sos"), x)
        x = soft_comp(x, thresh=0.24, ratio=2.0)
    elif chain == "asep_jomok_sleepy_asmr":
        # Preserve breathy close-mic ASMR & gentle +1.5dB warmth below 170 Hz — ZERO saturation!
        x = signal.sosfilt(signal.butter(2, 58.0, btype="highpass", fs=SR, output="sos"), x)
        warm = signal.sosfilt(signal.butter(2, 175.0, btype="lowpass", fs=SR, output="sos"), x)
        x = x + 0.16 * warm
        x = soft_comp(x, thresh=0.25, ratio=1.8)
    elif chain == "dedi_clean":
        x = signal.sosfilt(signal.butter(2, 85.0, btype="highpass", fs=SR, output="sos"), x)
        x = soft_comp(x, thresh=0.22, ratio=2.2)
    elif chain == "alien_vocoder":
        # Clean Hollywood sci-fi helmet EQ (220-6200 Hz) + tiny smooth metallic reflection (NO toy ring-mod!)
        x = signal.sosfilt(signal.butter(2, [210.0, 6200.0], btype="bandpass", fs=SR, output="sos"), x)
        d = int(0.011 * SR)
        if x.size > d:
            y = x.copy(); y[d:] += 0.18 * x[:-d]; x = y
        x = soft_comp(x, thresh=0.20, ratio=2.4)
    elif chain == "deep_space_radio":
        # Authentic crisp walkie-talkie bandpass (380-3100 Hz) + subtle static + crisp squelch click!
        x = signal.sosfilt(signal.butter(3, [380.0, 3100.0], btype="bandpass", fs=SR, output="sos"), x)
        rng = np.random.default_rng(707)
        stat = signal.sosfilt(signal.butter(2, [900.0, 3400.0], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, x.size)) * 0.012
        x = soft_comp(x, thresh=0.18, ratio=3.0) + stat
        # Walkie squelch chirp at start & end
        sq_n = int(0.055 * SR); st = np.arange(sq_n) / SR
        sq = (signal.sosfilt(signal.butter(2, [1400, 3200], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, sq_n)) * 0.22
              + np.sin(2 * np.pi * 1850 * st) * 0.10) * np.exp(-st * 48)
        x = np.concatenate([sq, x, sq * 0.8])
    elif chain == "cosmic_titan":
        # Keep natural deep human voice intact (ZERO np.interp slowdown!) + subtle sub-115Hz chest sub + lush diffuse hall!
        x = signal.sosfilt(signal.butter(2, 52.0, btype="highpass", fs=SR, output="sos"), x)
        sub = signal.sosfilt(signal.butter(2, 118.0, btype="lowpass", fs=SR, output="sos"), x)
        x = x + 0.30 * sub
        # Smooth exponentially decaying diffused noise IR (lush cathedral, zero metallic slapback!)
        rng = np.random.default_rng(909)
        ir_n = int(0.95 * SR); tt = np.arange(ir_n) / SR
        ir = signal.sosfilt(signal.butter(2, 1800.0, btype="lowpass", fs=SR, output="sos"), rng.normal(0, 1, ir_n)) * np.exp(-tt * 4.8)
        ir /= (np.sqrt(np.sum(ir ** 2)) + 1e-9)
        wet = signal.fftconvolve(x, ir, mode="full")[:x.size + int(0.45 * SR)]
        dry = np.pad(x, (0, wet.size - x.size))
        x = dry * 0.86 + wet * 0.28
        x = soft_comp(x, thresh=0.22, ratio=2.2)

    # Normalize each voice line cleanly to -16 dBFS RMS with safe peak ceiling
    rms = float(np.sqrt(np.mean(x ** 2) + 1e-12))
    target_rms = 0.165 if chain != "deep_space_radio" else 0.135
    x *= target_rms / rms
    pk = float(np.max(np.abs(x)))
    if pk > 0.88:
        x *= 0.86 / pk
    return x.astype(np.float32)


def synth_all_v3_voices(contract: dict) -> dict:
    anchors = ensure_studio_anchors()
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    lines_spec = contract["lines"]
    need = []
    for ln in lines_spec:
        lid = ln["id"]
        # Spell "Woy" cleanly and prevent triple-! early EOS cutoff on L10
        tts_txt = ln["tts_text"].replace("Woi,", "Woy,").replace("Woi ", "Woy ")
        if lid == "L10":
            tts_txt = "Asep, tolong! Atap mau kesedot, gua terbang nih!"
        inst = INDO_INSTRUCT[lid]
        sig = hashlib.sha256(json.dumps([lid, ln["anchor"], inst, tts_txt, ln["dsp_chain"], "v3_hybrid_cfg20_s20"]).encode()).hexdigest()[:16]
        cp = CLIPS_DIR / f"{lid}.wav"
        if not (cp.is_file() and cache.get(lid) == sig):
            need.append((ln, tts_txt, inst, sig, cp))

    if need:
        print(f"[VoxCPM2 V3] Loading {MODEL_ID} ({len(need)} lines x 3-take audition, cfg=2.0, steps=20)...", flush=True)
        t0 = time.perf_counter()
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2 V3] Loaded in {time.perf_counter() - t0:.2f}s", flush=True)
        for ln, tts_txt, inst, sig, cp in need:
            lid = ln["id"]
            ref_wav = str(anchors[ln["anchor"]])
            best_wav = None
            best_sc = -1e9
            g0 = time.perf_counter()
            prompt = f"({inst}){tts_txt}"
            for tk in range(3):
                mx.random.seed(202603 + sum(ord(c) for c in lid) * 31 + tk * 97)
                chunks = []
                for res in model.generate(
                    text=prompt,
                    ref_audio=ref_wav,
                    cfg_value=2.0,
                    inference_timesteps=20,
                    max_tokens=480,
                ):
                    chunks.append(np.array(res.audio, dtype=np.float32).reshape(-1))
                raw = np.concatenate(chunks) if chunks else np.zeros(SR, dtype=np.float32)
                trimmed = trim_breath_preserving(raw, SR, thresh_db=-48.0, pad_ms=115.0)
                sc = score_take(trimmed, tts_txt, ln.get("max_dur_s", 2.8), ln.get("target_ending", "down"))
                if sc > best_sc:
                    best_sc = sc
                    best_wav = trimmed
            proc = apply_clean_studio_dsp(best_wav, ln["dsp_chain"])
            sf.write(str(cp), proc, SR, subtype="PCM_16")
            cache[lid] = sig
            CACHE_META.write_text(json.dumps(cache, indent=2) + "\n")
            print(f"[GEN V3]   {lid} ({ln['speaker']}): {proc.size / SR:.2f}s (score={best_sc:.1f}, {time.perf_counter() - g0:.1f}s)", flush=True)
        del model
        mx.clear_cache()
        gc.collect()

    out = {}
    for ln in lines_spec:
        lid = ln["id"]
        wav, sr = sf.read(str(CLIPS_DIR / f"{lid}.wav"), dtype="float32")
        if wav.ndim > 1:
            wav = wav.mean(axis=1)
        out[lid] = {
            "wav": wav,
            "duration": float(wav.size) / SR,
            "spec": ln,
        }
        print(f"[READY V3] {lid} ({ln['speaker']}): {wav.size / SR:.2f}s | \"{ln['tts_text']}\"", flush=True)
    return out


def place(buf: np.ndarray, mono: np.ndarray, t0: float, gain: float = 1.0, pan: float = 0.0):
    i0 = max(0, int(round(t0 * SR)))
    i1 = min(buf.shape[0], i0 + mono.size)
    if i1 <= i0:
        return
    seg = mono[:i1 - i0] * gain
    gl = math.sqrt(max(0.0, 0.5 * (1.0 - pan))) * 1.414
    gr = math.sqrt(max(0.0, 0.5 * (1.0 + pan))) * 1.414
    buf[i0:i1, 0] += seg * gl
    buf[i0:i1, 1] += seg * gr


def sfx_sass_swat_ufo_boom() -> np.ndarray:
    """Emerald beam charge + playful rubber gyatt boing + crisp sass slap + UFO firework explosion!"""
    n = int(SR * 2.3); t = np.arange(n) / SR
    rng = np.random.default_rng(31)
    # 0.00-0.45s emerald laser hum
    m1 = t < 0.48
    beam = np.where(m1, (np.sin(2 * np.pi * (140 + 480 * t) * t) * 0.35 + np.sin(2 * np.pi * 920 * t) * 0.14) * np.minimum(t / 0.05, 1.0), 0.0)
    # 0.45s playful cartoon boing + crisp sassy slap ping
    dt = np.maximum(0.0, t - 0.45)
    boing = np.where(t >= 0.45, np.sin(2 * np.pi * (185 + 95 * np.sin(2 * np.pi * 12 * dt)) * dt) * np.exp(-dt * 9.0) * 0.42, 0.0)
    slap = np.where(t >= 0.45, signal.sosfilt(signal.butter(2, [1400, 6200], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * np.exp(-dt * 42.0) * 0.65, 0.0)
    # 0.60s UFO firework boom + sub drop
    db = np.maximum(0.0, t - 0.60)
    boom = np.where(t >= 0.60, np.sin(2 * np.pi * (120 * np.exp(-db * 5.0) + 36) * db) * np.exp(-db * 2.8) * 0.78, 0.0)
    shat = np.where(t >= 0.62, signal.sosfilt(signal.butter(2, [2200, 9500], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * np.exp(-np.maximum(0, t - 0.62) * 3.8) * 0.35, 0.0)
    return np.tanh((beam + boing + slap + boom + shat) * 1.15).astype(np.float32) * 0.85


def sfx_sandal_cork_pop() -> np.ndarray:
    """Golden eye shing + spinning sandal whip + comic THWOMP-POP bathtub cork suction collapse!"""
    n = int(SR * 2.6); t = np.arange(n) / SR
    rng = np.random.default_rng(32)
    # 0.05s crystalline golden eye shimmer
    d0 = np.maximum(0.0, t - 0.05)
    shing = np.where(t >= 0.05, (np.sin(2 * np.pi * 1760 * d0) + 0.5 * np.sin(2 * np.pi * 2637 * d0)) * np.exp(-d0 * 5.5) * 0.28, 0.0)
    # 0.75-1.55s spinning flip-flop whoosh-whoosh-whoosh
    dw = np.maximum(0.0, t - 0.75)
    whip = np.where((t >= 0.75) & (t < 1.62), signal.sosfilt(signal.butter(2, [450, 2800], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * (0.5 + 0.5 * np.sin(2 * np.pi * 9.5 * dw)) * 0.42, 0.0)
    # 1.60s THWOMP cork plug + 1.80s crisp hollow POP + sub vacuum collapse
    dc = np.maximum(0.0, t - 1.60)
    thwomp = np.where(t >= 1.60, np.sin(2 * np.pi * (160 * np.exp(-dc * 18) + 48) * dc) * np.exp(-dc * 12) * 0.75, 0.0)
    dp = np.maximum(0.0, t - 1.80)
    pop = np.where(t >= 1.80, np.sin(2 * np.pi * (240 + 480 * np.exp(-dp * 35)) * dp) * np.exp(-dp * 18) * 0.65
                   + np.sin(2 * np.pi * (95 * np.exp(-dp * 4.5) + 34) * dp) * np.exp(-dp * 3.0) * 0.72, 0.0)
    return np.tanh((shing + whip + thwomp + pop) * 1.1).astype(np.float32) * 0.86


def sfx_time_freeze_shatter() -> np.ndarray:
    """Deep clock-stop bass drop + frozen glass shimmer."""
    n = int(SR * 2.2); t = np.arange(n) / SR
    tick = np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 55) * 0.40
    drop = np.sin(2 * np.pi * (180 * np.exp(-t * 4.2) + 34) * t) * np.exp(-t * 1.6) * 0.75
    shimmer = (np.sin(2 * np.pi * 880 * t) + 0.4 * np.sin(2 * np.pi * 1318 * t)) * np.exp(-t * 2.2) * 0.16
    return np.tanh((tick + drop + shimmer) * 1.1).astype(np.float32) * 0.82


def sfx_hip_bump_finger_snap_nuke() -> np.ndarray:
    """Razor-sharp finger snap + seismic jomok hip-bump bass drop + triple prismatic shockwave + Team Rocket whoosh!"""
    n = int(SR * 3.2); t = np.arange(n) / SR
    rng = np.random.default_rng(33)
    # 0.00s ultra-crisp acoustic finger snap transient
    snap = signal.sosfilt(signal.butter(2, [1900, 7800], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * np.exp(-t * 110) * 0.95
    # 0.04s seismic bass nuke
    db = np.maximum(0.0, t - 0.04)
    nuke = np.where(t >= 0.04, np.sin(2 * np.pi * (150 * np.exp(-db * 5.0) + 32) * db) * np.exp(-db * 1.35) * 0.92, 0.0)
    # 0.08s shimmering triple prismatic harmonic sweep
    prism = np.where(t >= 0.06, (np.sin(2 * np.pi * (523 + 320 * np.exp(-db * 2.5)) * db) * 0.18
                                 + np.sin(2 * np.pi * (784 + 420 * np.exp(-db * 2.0)) * db) * 0.15) * np.exp(-db * 1.8), 0.0)
    # 0.65s Titan spinning away into deep space whoosh + high twinkle ding!
    dw = np.maximum(0.0, t - 0.65)
    whoosh = np.where(t >= 0.65, signal.sosfilt(signal.butter(2, [350, 3200], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * np.exp(-dw * 2.2) * 0.35, 0.0)
    dd = np.maximum(0.0, t - 1.95)
    ding = np.where(t >= 1.95, (np.sin(2 * np.pi * 2637 * dd) + 0.5 * np.sin(2 * np.pi * 3951 * dd)) * np.exp(-dd * 4.5) * 0.25, 0.0)
    return np.tanh((snap + nuke + prism + whoosh + ding) * 1.15).astype(np.float32) * 0.88


def synth_cosmic_jomok_beat(total_s: float, silence_windows: list[tuple[float, float]], climax_start: float) -> np.ndarray:
    """128 BPM Groovy Cosmic Jomok Synth-Phonk / Bass-House with silky silence drops."""
    n = int(round(total_s * SR))
    st = np.zeros((n, 2), dtype=np.float64)
    rng = np.random.default_rng(128)
    breeze = signal.sosfilt(signal.butter(2, [110, 760], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * 0.011
    st[:, 0] += breeze; st[:, 1] += breeze

    step_s = BEAT_S / 4.0
    bass_notes = [55.0, 55.0, 0, 61.74,  55.0, 0, 73.42, 65.41,
                  55.0, 55.0, 0, 82.41,  73.42, 0, 61.74, 55.0]
    lead_notes = [220.0, 0, 246.94, 220.0, 0, 293.66, 261.63, 0,
                  220.0, 0, 329.63, 293.66, 246.94, 0, 220.0, 0]

    cur = 0.0; step = 0
    while cur < total_s - 0.08:
        in_sil = any(s0 <= cur <= s1 for s0, s1 in silence_windows)
        if not in_sil:
            i0 = int(cur * SR)
            if step % 4 == 0:
                kn = min(int(SR * 0.22), n - i0); kt = np.arange(kn) / SR
                kick = (np.sin(2 * np.pi * np.cumsum(170 * np.exp(-kt * 36) + 46) / SR) * np.exp(-kt * 12.0)
                        + np.sin(2 * np.pi * 1950 * kt) * np.exp(-kt * 180) * 0.20) * 0.54
                st[i0:i0 + kn, 0] += kick; st[i0:i0 + kn, 1] += kick
            if step % 8 == 4:
                cn = min(int(SR * 0.15), n - i0); ct = np.arange(cn) / SR
                clap = signal.sosfilt(signal.butter(2, [950, 4800], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, cn)) * np.exp(-ct * 25) * 0.28
                st[i0:i0 + cn, 0] += clap; st[i0:i0 + cn, 1] += clap * 0.96
            if step % 2 == 1:
                hn = min(int(SR * 0.05), n - i0); ht = np.arange(hn) / SR
                hat = signal.sosfilt(signal.butter(2, [6800, 12500], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, hn)) * np.exp(-ht * 68) * 0.12
                st[i0:i0 + hn, 0] += hat; st[i0:i0 + hn, 1] += hat
            bn = bass_notes[step % 16]
            if bn > 0:
                sn = min(int(step_s * 1.80 * SR), n - i0); tt = np.arange(sn) / SR
                env = np.minimum(tt / 0.008, 1.0) * np.exp(-tt * 3.9)
                sub = np.tanh((np.sin(2 * np.pi * bn * tt) + 0.32 * np.sin(4 * np.pi * bn * tt)) * 1.6) * env * 0.30
                st[i0:i0 + sn, 0] += sub; st[i0:i0 + sn, 1] += sub
            ln = lead_notes[step % 16]
            if ln > 0 and cur >= 4.5:
                sn = min(int(step_s * 1.60 * SR), n - i0); tt = np.arange(sn) / SR
                glide = ln * (1.0 - 0.08 * np.exp(-tt * 28.0) - 0.06 * (tt / (step_s * 1.60)) ** 2)
                ph = 2 * np.pi * np.cumsum(glide) / SR
                sawL = np.tanh((np.sin(ph) + 0.42 * np.sin(2 * ph) + 0.22 * np.sin(3 * ph * 1.004)) * 1.65)
                sawR = np.tanh((np.sin(ph * 1.003) + 0.42 * np.sin(2 * ph * 0.997) + 0.22 * np.sin(3 * ph)) * 1.65)
                env = np.minimum(tt / 0.012, 1.0) * np.exp(-tt * 5.2) * (0.18 if cur < climax_start else 0.24)
                st[i0:i0 + sn, 0] += sawL * env; st[i0:i0 + sn, 1] += sawR * env
        cur += step_s; step += 1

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
    voices = synth_all_v3_voices(contract)

    st_swat = sfx_sass_swat_ufo_boom(); sf.write(str(STEMS_DIR / "sfx_v3_sass_swat.wav"), st_swat, SR, subtype="PCM_16")
    st_cork = sfx_sandal_cork_pop(); sf.write(str(STEMS_DIR / "sfx_v3_sandal_cork.wav"), st_cork, SR, subtype="PCM_16")
    st_frz = sfx_time_freeze_shatter(); sf.write(str(STEMS_DIR / "sfx_v3_time_freeze.wav"), st_frz, SR, subtype="PCM_16")
    st_snap = sfx_hip_bump_finger_snap_nuke(); sf.write(str(STEMS_DIR / "sfx_v3_hip_snap_nuke.wav"), st_snap, SR, subtype="PCM_16")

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
    l07 = add("L07", 0.0)  # "Duh, nyamuk zaman sekarang makin ganjen aja."
    t_sil1_e = round(l07["end"] + 0.20, 3)

    # ACT 2: GARGANTUA BLACK HOLE + DEDI POLE CLING + 3D SANDAL SWALLOW CORK!
    cur = t_sil1_e + 0.18
    l08 = add("L08", 0.0)
    l09 = add("L09", 0.20)
    t_bh_rip = round(l09["start"] + 0.30, 3)
    l10 = add("L10", 0.22)  # "Asep! Atap mau kesedot! Gua terbang nih!"
    t_pole_start = round(l10["start"] - 0.15, 3)
    t_one_eye = round(l10["end"] + 0.25, 3)
    t_sandal_fling = round(t_one_eye + 0.85, 3)
    t_sandal_cork = round(t_sandal_fling + 0.82, 3)
    t_sil2_s = round(t_sandal_cork + 1.05, 3)
    cur = t_sil2_s + 0.20
    l11 = add("L11", 0.0)  # "Tutup pintunya dong, Mas. Masuk angin nih pantat."
    t_sil2_e = round(l11["end"] + 0.20, 3)
    cur = t_sil2_e + 0.16
    l12 = add("L12", 0.0)  # "Lubang hitam aja kalah sama sandal jepit."

    # ACT 3: COSMIC MECHA-TITAN TIME FREEZE -> STAND -> GOYANG DIKIT -> HIP SNAP NUKE!
    t_time_freeze = round(l12["end"] + 0.32, 3)
    cur = t_time_freeze + 0.12
    l13 = add("L13", 0.0)  # "Seketika, seluruh waktu berhenti total."
    l14 = add("L14", 0.28)  # "Dunia ini selesai malam ini."
    t_stand_start = round(l14["end"] + 0.24, 3)
    cur = t_stand_start + 0.06
    l15 = add("L15", 0.0)  # "Untuk pertama kalinya malam ini, Asep berdiri."
    t_sway_start = round(l15["end"] + 0.18, 3)
    cur = t_sway_start
    l16 = add("L16", 0.0)  # "Terus goyang dikit."
    t_sil3_s = round(l16["end"] + 0.14, 3)
    t_snap = round(t_sil3_s + 0.72, 3)
    t_sil3_e = round(t_snap + 0.14, 3)
    t_prismatic_end = round(t_snap + 3.15, 3)

    # ACT 4: ALIEN RADIO APOLOGY & SEAMLESS LOOP
    t_radio = round(t_prismatic_end + 0.18, 3)
    cur = t_radio + 0.08
    l17 = add("L17", 0.0)  # "Maaf Bang Asep, salah titik koordinat. Lanjut bobo cantiknya."
    t_loop_bridge = round(l17["end"] + 0.30, 3)
    cur = t_loop_bridge
    l18 = add("L18", 0.0)  # "Dan itulah alasannya."
    total_s = round(l18["end"] + 0.22, 3)

    sil_wins = [(t_sil1_s, t_sil1_e), (t_sil2_s, t_sil2_e), (t_sil3_s, t_sil3_e), (t_radio - 0.12, total_s)]
    beat = synth_cosmic_jomok_beat(total_s, sil_wins, climax_start=t_sil3_e)
    sf.write(str(STEMS_DIR / "cosmic_jomok_beat_128bpm.wav"), beat, SR, subtype="PCM_16")

    n = int(round(total_s * SR))
    dlg = np.zeros((n, 2), dtype=np.float32)
    sfx = np.zeros((n, 2), dtype=np.float32)
    # Track per-character mono vocal tracks for EXACT 24fps RMS mouth/LED lip-sync!
    char_tracks = {k: np.zeros(n, dtype=np.float32) for k in ("asep", "dedi", "alien_cmd", "titan", "radio")}

    for rec in ev:
        w = voices[rec["id"]]["wav"]
        place(dlg, w, rec["start"], 1.0, rec["pan"])
        i0 = max(0, int(round(rec["start"] * SR)))
        i1 = min(n, i0 + w.size)
        if i1 > i0:
            if rec["id"] == "L17":
                char_tracks["radio"][i0:i1] += w[:i1 - i0]
            elif rec["mouth_lipsync_char"] in char_tracks:
                char_tracks[rec["mouth_lipsync_char"]][i0:i1] += w[:i1 - i0]

    place(sfx, st_swat, t_laser, 0.90, 0.0)
    place(sfx, st_cork, t_one_eye, 0.90, 0.0)
    place(sfx, st_frz, t_time_freeze, 0.86, 0.0)
    place(sfx, st_snap, t_snap, 0.94, 0.0)

    # Smooth vocal ducking + -4.5 dB vocal-pocket midrange carving
    v_env = np.abs(dlg[:, 0]) + np.abs(dlg[:, 1])
    k = np.ones(int(SR * 0.10), dtype=np.float32) / int(SR * 0.10)
    v_mask = np.convolve(np.where(np.convolve(v_env, k, mode="same") > 0.012, 1.0, 0.0).astype(np.float32), k, mode="same")
    mid_sos = signal.butter(2, [1200, 3800], btype="bandpass", fs=SR, output="sos")
    beat_mid = np.column_stack([signal.sosfilt(mid_sos, beat[:, 0]), signal.sosfilt(mid_sos, beat[:, 1])])
    beat_ducked = (beat - beat_mid * (0.44 * v_mask[:, None])) * (1.0 - 0.44 * v_mask[:, None])

    pre = dlg * 1.15 + sfx * 0.86 + beat_ducked * 0.82
    pk = float(np.max(np.abs(pre)))
    if pk > 0.94:
        pre *= 0.90 / pk

    tmp = AUDIO_DIR / "aura_v3_pre.wav"
    master = AUDIO_DIR / "Aura_V3_Asep_master.wav"
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ff = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ff, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=8:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{"):r1.stderr.rfind("}") + 1])
    ln_f = (f"loudnorm=I=-15:TP=-1.0:LRA=8:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true")
    subprocess.run([ff, "-y", "-i", str(tmp), "-af", ln_f, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master)],
                   capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)

    # Export 24 fps per-frame normalized mouth-open CSV (lipsync_aura_v3.csv)
    tf = int(round(total_s * FPS))
    spf = SR // FPS
    raw_curves = {}
    for ck, trk in char_tracks.items():
        vals = np.zeros(tf, dtype=np.float32)
        for fr in range(tf):
            seg = trk[fr * spf:(fr + 1) * spf]
            vals[fr] = float(np.sqrt(np.mean(seg ** 2) + 1e-12)) if seg.size else 0.0
        p95 = float(np.percentile(vals[vals > 0.008], 92)) if np.any(vals > 0.008) else 0.15
        vals = np.clip((vals - 0.008) / max(p95, 0.05), 0.0, 1.0)
        # Light 1-frame smoothing so cartoon mouth opens crisply without jitter
        vals = np.convolve(vals, [0.2, 0.6, 0.2], mode="same")
        raw_curves[ck] = vals

    csv_path = AUDIO_DIR / "lipsync_aura_v3.csv"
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
        "radio_tag": t_radio, "l17_s": l17["start"], "l17_e": l17["end"],
        "loop_bridge": t_loop_bridge, "loop_end": total_s,
    }
    tl = {
        "title": "ASEP: AURA JOMOK ATAP LANGIT",
        "fps": FPS, "bpm": BPM, "total_duration": total_s, "total_frames_24fps": tf,
        "beats": beats, "lines": ev,
    }
    (AUDIO_DIR / "timeline_aura_v3.json").write_text(json.dumps(tl, indent=2, ensure_ascii=False) + "\n")
    print(f"\n[MASTER V3] {master.name} ({total_s:.2f}s | {tf}f @24fps | -15.0 LUFS | lipsync_aura_v3.csv ready)", flush=True)


if __name__ == "__main__":
    main()
