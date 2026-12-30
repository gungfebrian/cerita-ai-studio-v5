#!/usr/bin/env python3
"""
Film 04 · Struk Terakhir — Episode 01 ("Rp 18,5 Juta yang Hilang")
Social-Betrayal / Karma Office Thriller Audio Pipeline (RULES-SUARA-VOXCPM2.md compliant):
- 2 BRAND-NEW voices: Bu Wulan (39F calm authoritative low-alto) & Raka (26M fast entitled nephew tenor).
- ZERO '...' ellipses in any TTS input; real Python silence gaps; per-line SHA-256 cache.
- Tactile office thriller sound design: thermal printer zrrt-rip, 60Hz fluorescent hum,
  wall clock tick-tock, 3.2s Peredaan silence + ceramic mug clink, sharp sub-bass checkmate drop!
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

EP_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/04-Struk-Terakhir/E01")
AUDIO_DIR = EP_ROOT / "Audio"
CLIPS_DIR = AUDIO_DIR / "clips"
ANCHOR_DIR = AUDIO_DIR / "anchors"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)
ANCHOR_DIR.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache.json"

ANCHOR_SPECS = {
    "wulan": (
        "Indonesian mature woman age 39, senior finance manager, calm composed warm low-alto voice, clear precise Jakarta professional diction, unhurried quiet authority, studio close-mic",
        "Selamat sore. Semua dokumen keuangan bulan ini sudah saya periksa dengan teliti.",
    ),
    "raka": (
        "Indonesian young man age 26, cocky impatient office coordinator, bright fast slightly defensive Jakarta tenor voice, crisp casual office cadence, studio close-mic",
        "Bu, tolong dipercepat ya, jadwal saya sore ini padat sekali dan klien sudah menunggu.",
    ),
}

# ZERO '...' inside text! Crisp periods/commas/exclamation only!
LINES = [
    ("L01a_Wulan_VO", "wulan_vo", "wulan",
     "Indonesian mature woman age 39 calm razor-sharp authority, cool deliberate measured statement",
     "Delapan belas juta lima ratus.", "Faktur: Rp 18.500.000."),
    ("L01b_Wulan_VO", "wulan_vo", "wulan",
     "Indonesian mature woman age 39 calm cool contrast revealing fraud, crisp low-alto descending period",
     "Di struk asli, cuma dua setengah juta.", "Di struk asli,\ncuma Rp 2.500.000."),
    ("L02a_Raka_Setup", "raka", "raka",
     "Indonesian young man age 26 cocky smug impatient office nephew speaking smoothly",
     "Bu Wulan, itu uang klien mendesak. Om saya udah setuju kok.", "\"Itu uang klien mendesak.\nOm saya udah setuju kok.\""),
    ("L02b_Raka_Push", "raka", "raka",
     "Indonesian young man age 26 dismissive arrogant urging quick signature",
     "Ibu tinggal tanda tangan. Jangan bikin ribet.", "\"Ibu tinggal tanda tangan.\nJangan bikin ribet.\""),
    ("L03a_Raka_Threat", "raka", "raka",
     "Indonesian young man age 26 defensive irritated higher pitch warning firmly",
     "Lagian struk itu bukan urusan Ibu.", "\"Struk itu bukan urusan Ibu.\""),
    ("L03b_Raka_Report", "raka", "raka",
     "Indonesian young man age 26 tense sharp threatening boss's nephew tone",
     "Kalau telat cair, Ibu saya laporin menghambat kerja!", "\"Kalau telat cair, Ibu saya laporin\nmenghambat kerja!\""),
    ("L04a_Wulan_Flip", "wulan_live", "wulan",
     "Indonesian mature woman age 39 icy polite calm devastation, steady unhurried low-alto",
     "Ini bukan struk klien, Raka.", "\"Ini bukan struk klien, Raka.\""),
    ("L04b_Wulan_VIP", "wulan_live", "wulan",
     "Indonesian mature woman age 39 calm surgical precision exposing midnight VIP karaoke charge",
     "Jam sembilan lewat empat tujuh malam, kartu kantor dipakai di ruang VIP.", "\"Jam 21.47, kartu kantor dipakai\ndi ruang karaoke VIP.\""),
    ("L04c_Wulan_Transfer", "wulan_live", "wulan",
     "Indonesian mature woman age 39 cold quiet finality revealing personal account transfer",
     "Dan sisanya sudah ditransfer balik ke rekening pribadi.", "\"Sisanya ditransfer balik\nke rekening pribadi.\""),
    ("L06a_Wulan_Twist", "wulan_live", "wulan",
     "Indonesian mature woman age 39 calm chilling checkmate irony, slow deliberate revelation",
     "Lucunya, nama otorisasi di bawah sini bukan nama kamu.", "\"Lucunya, nama otorisasi di sini\nbukan nama kamu.\""),
    ("L06b_Wulan_Ultimatum", "wulan_live", "wulan",
     "Indonesian mature woman age 39 poised polite terrifying ultimatum, crisp question",
     "Mau saya kirim ke grup keluarga Om kamu sekarang, atau kamu cerita sendiri?", "\"Kirim ke grup keluarga Om kamu,\natau kamu cerita sendiri?\""),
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


def normalize_rms(wav: np.ndarray, target_dbfs: float = -18.2, max_peak: float = 0.86) -> np.ndarray:
    rms = float(np.sqrt(np.mean(wav ** 2) + 1e-12))
    out = wav * ((10.0 ** (target_dbfs / 20.0)) / rms)
    pk = float(np.max(np.abs(out))) if out.size else 0.0
    if pk > max_peak:
        out *= max_peak / pk
    return out.astype(np.float32)


def synth_all_voices() -> dict:
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    need_anchors = [k for k in ANCHOR_SPECS if not (ANCHOR_DIR / f"{k}_Anchor.wav").is_file()]
    need_lines = []
    for lid, spk, akey, instr, txt, _ in LINES:
        h = hashlib.sha256(f"{MODEL_ID}|{akey}|{instr}|{txt}".encode()).hexdigest()[:16]
        if not (CLIPS_DIR / f"{lid}.wav").is_file() or cache.get(lid) != h:
            need_lines.append((lid, h))

    model = None
    if need_anchors or need_lines:
        t0 = time.perf_counter()
        print(f"[VoxCPM2 F04] Loading {MODEL_ID} (anchors={len(need_anchors)}, lines={len(need_lines)})...")
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2 F04] Loaded in {time.perf_counter() - t0:.2f}s")

    anchors = {}
    for akey, (instr, txt) in ANCHOR_SPECS.items():
        ap = ANCHOR_DIR / f"{akey}_Anchor.wav"
        if ap.is_file():
            w, _ = sf.read(str(ap), dtype="float32")
            if w.ndim > 1: w = w.mean(axis=1)
        else:
            chunks = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, instruct=instr, inference_timesteps=16, cfg_value=2.2, max_tokens=420)]
            w = normalize_rms(trim_silence(np.concatenate(chunks), SR), target_dbfs=-18.5)
            sf.write(str(ap), w, SR, subtype="PCM_16")
            print(f"[ANCHOR] {ap.name}: {len(w)/SR:.2f}s")
            del chunks; gc.collect(); mx.clear_cache()
        anchors[akey] = mx.array(w)

    results = {}
    need_map = dict(need_lines)
    for lid, speaker, akey, instr, txt, sub in LINES:
        out_p = CLIPS_DIR / f"{lid}.wav"
        if lid in need_map:
            ct0 = time.perf_counter()
            chunks = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, ref_audio=anchors[akey], instruct=instr, inference_timesteps=16, cfg_value=2.25, max_tokens=420)]
            wav = normalize_rms(trim_silence(np.concatenate(chunks), SR), target_dbfs=-18.2)
            sf.write(str(out_p), wav, SR, subtype="PCM_16")
            cache[lid] = need_map[lid]
            print(f"[GEN]    {lid}: {len(wav)/SR:.2f}s ({time.perf_counter()-ct0:.2f}s)")
            del chunks; gc.collect(); mx.clear_cache()
        else:
            wav, _ = sf.read(str(out_p), dtype="float32")
            if wav.ndim > 1: wav = wav.mean(axis=1)
            print(f"[CACHE]  {lid}: {len(wav)/SR:.2f}s")
        results[lid] = {"id": lid, "speaker": speaker, "wav": wav, "duration": round(len(wav)/float(SR), 3), "sub": sub}

    if model is not None:
        del model; gc.collect(); mx.clear_cache()
    CACHE_META.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n")
    return results


def place_stereo(buf: np.ndarray, mono: np.ndarray, start_s: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(start_s * SR))
    if i0 >= len(buf) or mono.size == 0: return
    i1 = min(len(buf), i0 + len(mono))
    n = i1 - i0
    if n <= 0: return
    ang = (pan + 1.0) * 0.25 * math.pi
    buf[i0:i1, 0] += mono[:n] * (gain * math.cos(ang))
    buf[i0:i1, 1] += mono[:n] * (gain * math.sin(ang))


def synth_thermal_rip(sr: int = SR) -> np.ndarray:
    """Signature thermal receipt printer zrrt-rip!"""
    n = int(sr * 0.42)
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(14)
    zrrt = np.sin(2*np.pi*320*t) * (0.5 + 0.5*np.sin(2*np.pi*52*t)) * (t < 0.24) * 0.24
    rip_m = (t >= 0.24) & (t < 0.40)
    sos = signal.butter(3, [1800, 7200], btype="bandpass", fs=sr, output="sos")
    rip = signal.sosfilt(sos, rng.normal(0, 1, size=n)) * rip_m * 0.34
    return (zrrt + rip).astype(np.float32)


def synth_clock_tick(sr: int = SR, hi: bool = True) -> np.ndarray:
    t = np.arange(int(sr * 0.028), dtype=np.float64) / sr
    return (np.sin(2*np.pi*(2650 if hi else 2100)*t) * np.exp(-t*150) * 0.26).astype(np.float32)


def synth_mug_clink(sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * 0.24), dtype=np.float64) / sr
    return ((0.6*np.sin(2*np.pi*1950*t) + 0.4*np.sin(2*np.pi*3420*t)) * np.exp(-t*22) * 0.28).astype(np.float32)


def synth_sub_drop(sr: int = SR, dur: float = 1.2) -> np.ndarray:
    t = np.arange(int(sr * dur), dtype=np.float64) / sr
    freq = 64.0 * np.exp(-t*0.9) + 36.0
    return (np.sin(2*np.pi*np.cumsum(freq)/sr) * np.minimum(t/0.015, 1.0) * np.exp(-t*2.4) * 0.46).astype(np.float32)


def synth_office_bed(total_s: float, tension_start: float, peredaan_start: float, rehook_start: float, sr: int = SR) -> np.ndarray:
    n = int(round(total_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    out = np.zeros((n, 2), dtype=np.float64)

    # Low 60Hz fluorescent hum + subtle office air tone (replaces music in Beats 1-3!)
    hum = (0.6*np.sin(2*np.pi*60*t) + 0.25*np.sin(2*np.pi*120*t) + 0.10*np.sin(2*np.pi*180*t)) * 0.014
    rng = np.random.default_rng(88)
    air = signal.sosfilt(signal.butter(2, [120, 620], btype="bandpass", fs=sr, output="sos"), rng.normal(0, 1, size=n)) * 0.010
    out[:, 0] += hum + air
    out[:, 1] += hum + air

    # Dark thriller cello/bass drone enters subtly during twist -> DEAD SILENCE in Peredaan -> intense rising sting in Re-Hook!
    i_t = int(tension_start * sr)
    i_p = int(peredaan_start * sr)
    i_r = int(rehook_start * sr)
    if i_p > i_t:
        tt = t[i_t:i_p] - tension_start
        drone = (0.6*np.sin(2*np.pi*73.42*tt) + 0.3*np.sin(2*np.pi*110.0*tt)) * np.minimum(tt/0.5, 1.0) * 0.055
        out[i_t:i_p, 0] += drone; out[i_t:i_p, 1] += drone
    if n > i_r:
        tr = t[i_r:] - rehook_start
        prog = np.clip(tr / max(0.5, total_s - rehook_start), 0.0, 1.0)
        sting = (0.55*np.sin(2*np.pi*73.42*tr) + 0.35*np.sin(2*np.pi*146.83*tr) + 0.20*np.sin(2*np.pi*155.56*tr)) * (0.04 + 0.11 * (prog**1.5))
        fade_end = np.clip((total_s - t[i_r:]) / 0.08, 0.0, 1.0)
        out[i_r:, 0] += sting * fade_end; out[i_r:, 1] += sting * fade_end * 1.03

    return out.astype(np.float32)


def main():
    lines = synth_all_voices()
    cur = 0.32
    events = []

    def add(lid: str, pre_gap: float, pan: float = 0.0):
        nonlocal cur
        cur += pre_gap
        it = lines[lid]
        s, e = round(cur, 3), round(cur + it["duration"], 3)
        cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "duration": it["duration"], "pan": pan, "sub": it["sub"]}
        events.append(ev)
        return ev

    # B01: Hook (Printer rip + invoice vs receipt proof-object)
    b01_start = 0.0
    _ = add("L01a_Wulan_VO", 0.0, pan=0.0)
    e1b = add("L01b_Wulan_VO", 0.25, pan=0.0)
    b01_end = round(e1b["end"] + 0.22, 3)

    # B02: Setup (Raka smugly demanding signature)
    b02_start = b01_end; cur = b02_start
    _ = add("L02a_Raka_Setup", 0.14, pan=0.16)
    e2b = add("L02b_Raka_Push", 0.20, pan=0.16)
    b02_end = round(e2b["end"] + 0.20, 3)

    # B03: Escalation (Raka tries snatching receipt, Wulan pins it with one finger!)
    b03_start = b02_end; cur = b03_start
    _ = add("L03a_Raka_Threat", 0.14, pan=0.16)
    e3b = add("L03b_Raka_Report", 0.18, pan=0.16)
    b03_end = round(e3b["end"] + 0.24, 3)

    # B04: Twist Climax (Receipt flips: 21:47 VIP!)
    b04_start = b03_end; cur = b04_start
    e4a = add("L04a_Wulan_Flip", 0.20, pan=-0.16)
    e4b = add("L04b_Wulan_VIP", 0.28, pan=-0.16)
    e4c = add("L04c_Wulan_Transfer", 0.28, pan=-0.16)
    b04_end = round(e4c["end"] + 0.22, 3)

    # B05: Peredaan (2.6s pure silent tension + ceramic mug clink!)
    b05_start = b04_end
    clink_t = round(b05_start + 0.95, 3)
    b05_end = round(b05_start + 2.55, 3)

    # B06: Re-Hook Checkmate (Phone reveals PAK HENDRA boss authorization!)
    b06_start = b05_end; cur = b06_start
    e6a = add("L06a_Wulan_Twist", 0.15, pan=-0.14)
    sub_t = round(e6a["start"] + 0.05, 3)
    e6b = add("L06b_Wulan_Ultimatum", 0.34, pan=-0.14)
    total_s = round(e6b["end"] + 1.35, 3)

    print(f"[TIMELINE F04-E01] Total = {total_s:.3f}s | B01 ..{b01_end} | B02 ..{b02_end} | B03 ..{b03_end} | B04 ..{b04_end} | B05 ..{b05_end} | B06 ..{total_s}")

    n = int(round(total_s * SR))
    dlg = np.zeros((n, 2), dtype=np.float32)
    sfx = np.zeros((n, 2), dtype=np.float32)
    for ev in events:
        place_stereo(dlg, lines[ev["id"]]["wav"], ev["start"], gain=1.0, pan=ev["pan"])

    place_stereo(sfx, synth_thermal_rip(SR), 0.02, gain=0.88)
    # Dry wall-clock tick during Beat 3 escalation
    tt = b03_start
    ti = 0
    while tt < b04_start - 0.15:
        place_stereo(sfx, synth_clock_tick(SR, hi=(ti % 2 == 0)), tt, gain=0.55, pan=0.22)
        tt += 0.50; ti += 1
    place_stereo(sfx, synth_sub_drop(SR, 0.95), e4b["start"] + 1.2, gain=0.55)
    place_stereo(sfx, synth_mug_clink(SR), clink_t, gain=0.86, pan=-0.18)
    place_stereo(sfx, synth_sub_drop(SR, 1.3), sub_t, gain=0.92)

    bed = synth_office_bed(total_s, b04_start, b05_start, b06_start, SR)
    pre = dlg * 1.06 + sfx * 0.88 + bed * 0.95
    pk = float(np.max(np.abs(pre)))
    if pk > 0.92: pre *= 0.90 / pk

    tmp = AUDIO_DIR / "F04_E01_pre.wav"
    master = AUDIO_DIR / "F04_E01_master.wav"
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ffmpeg, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{") : r1.stderr.rfind("}") + 1])
    ln = f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
    subprocess.run([ffmpeg, "-y", "-i", str(tmp), "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master)], capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)

    # Lip-sync 30fps CSV (VO does not move lips!)
    total_frames = int(round(total_s * FPS))
    w_m = np.zeros(n, dtype=np.float32); r_m = np.zeros(n, dtype=np.float32)
    for ev in events:
        w = lines[ev["id"]]["wav"]
        i0, i1 = int(round(ev["start"]*SR)), min(n, int(round(ev["start"]*SR)) + len(w))
        if i1 <= i0: continue
        if ev["speaker"] == "wulan_live": w_m[i0:i1] += np.abs(w[:i1-i0])
        elif ev["speaker"] == "raka": r_m[i0:i1] += np.abs(w[:i1-i0])

    rows = ["frame,time,wulan_mouth,raka_mouth"]
    spf = SR / float(FPS)
    wp = rp = 0.0
    for fr in range(total_frames):
        s0, s1 = int(fr*spf), min(n, int((fr+1)*spf))
        wm = min(1.0, float(np.mean(w_m[s0:s1])*7.2)) if s1 > s0 else 0.0
        rm = min(1.0, float(np.mean(r_m[s0:s1])*7.2)) if s1 > s0 else 0.0
        wp, rp = 0.55*wm + 0.45*wp, 0.55*rm + 0.45*rp
        rows.append(f"{fr},{fr/FPS:.4f},{wp:.3f},{rp:.3f}")
    (AUDIO_DIR / "F04_E01_lipsync_30fps.csv").write_text("\n".join(rows) + "\n")

    tl = {
        "fps": FPS, "total_duration": total_s, "total_frames": total_frames,
        "beats": {
            "b01_start": b01_start, "b01_end": b01_end, "b02_start": b02_start, "b02_end": b02_end,
            "b03_start": b03_start, "b03_end": b03_end, "b04_start": b04_start, "vip_t": e4b["start"], "b04_end": b04_end,
            "b05_start": b05_start, "clink_t": clink_t, "b05_end": b05_end,
            "b06_start": b06_start, "sub_t": sub_t, "b06_end": total_s,
        },
        "lines": events,
    }
    (AUDIO_DIR / "timeline_f04_e01.json").write_text(json.dumps(tl, indent=2, ensure_ascii=False) + "\n")
    print(f"[MASTER F04] Saved {master.name} ({total_s:.2f}s, {total_frames} frames)")


if __name__ == "__main__":
    main()
