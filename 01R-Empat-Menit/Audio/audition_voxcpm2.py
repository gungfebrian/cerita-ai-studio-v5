#!/usr/bin/env python3
"""
VoxCPM2-4bit (MLX, 48 kHz) Indonesian Voice Audition for 01R · Empat Menit.
Loads the quantized model ONCE, synthesizes 3 expressive audition lines,
clears MLX Metal cache between clips to protect unified RAM, and writes
48 kHz PCM WAV files.
"""
import gc
import time
from pathlib import Path
import numpy as np
import soundfile as sf
import mlx.core as mx
from mlx_audio.tts.utils import load_model

MODEL_ID = "mlx-community/VoxCPM2-4bit"
OUT_DIR = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/Audition-VoxCPM2")
OUT_DIR.mkdir(parents=True, exist_ok=True)

CLIPS = [
    (
        "01_Sari_Playful_VoxCPM2.wav",
        "Indonesian young woman, age 24, warm bright playful teasing conversational voice, natural relaxed Jakarta-coastal Indonesian accent, smiling tone",
        "Ayo tebak, habis lupa, berapa lama kamu naksir aku lagi?",
    ),
    (
        "02_Sari_Heartbreak_VoxCPM2.wav",
        "Indonesian young woman, age 24, soft quiet trembling heartbroken voice, slow intimate vulnerable sad delivery, slight breathy sigh, natural Indonesian accent",
        "Aku nggak nyangka... dia beneran mau mutusin aku.",
    ),
    (
        "03_Bima_Warm_VoxCPM2.wav",
        "Indonesian young man, age 25, warm gentle friendly conversational voice, sincere relaxed natural Indonesian accent, slight fond chuckle at start then gentle concern",
        "Empat menit lah, rekor tuh! Tapi Rii... kalau hari ini aku nggak nyamperin, naik bus duluan ya.",
    ),
]


def main():
    t0 = time.perf_counter()
    print(f"[VoxCPM2] Loading {MODEL_ID} ...")
    model = load_model(MODEL_ID)
    print(f"[VoxCPM2] Loaded in {time.perf_counter() - t0:.2f}s (sample_rate={model.sample_rate})")

    for filename, instruct, text in CLIPS:
        ct0 = time.perf_counter()
        chunks = []
        sr = model.sample_rate
        for res in model.generate(
            text=text,
            instruct=instruct,
            inference_timesteps=15,
            cfg_value=2.2,
            max_tokens=600,
        ):
            audio = np.asarray(res.audio, dtype=np.float32).reshape(-1)
            chunks.append(audio)
            if getattr(res, "sample_rate", None):
                sr = res.sample_rate

        wav = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
        # Light peak safety normalization to -1 dBFS (0.89) if clipping, otherwise preserve dynamics
        peak = float(np.max(np.abs(wav))) if wav.size else 0.0
        if peak > 0.92:
            wav = wav * (0.89 / peak)

        out_path = OUT_DIR / filename
        sf.write(str(out_path), wav, sr, subtype="PCM_16")
        dur = len(wav) / float(sr)
        elapsed = time.perf_counter() - ct0
        rtf = elapsed / max(dur, 1e-6)
        print(f"[OK] {filename}: {dur:.2f}s @ {sr}Hz (gen {elapsed:.2f}s, RTF {rtf:.2f}x, peak {peak:.3f})")

        del chunks, wav
        gc.collect()
        mx.clear_cache()

    print(f"[DONE] All {len(CLIPS)} clips saved to {OUT_DIR} in {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    main()
