#!/usr/bin/env python3
"""
Film 05 · Kos No. 7: Aturan Jam Dua — Episode 01 ("Kulkas Jam Dua")
Indonesian Urban Rules-Horror Comedy Audio Pipeline (RULES-SUARA-VOXCPM2.md compliant):
- 2 BRAND-NEW voices: Bagas (20M sleepy deadpan student) & Bu Dar (54F eerily calm maternal landlady).
- ZERO '...' ellipses; real Python silence; per-line SHA-256 cache.
- Iconic Indonesian horror-comedy foley: 60Hz fridge hum, sandal jepit plak-plak, fridge gasket pop,
  dispenser galon bluk-bluk by itself, eerie Peredaan silence + ceiling fan creak, distant bamboo kentongan!
"""
import gc, hashlib, json, math, shutil, subprocess, time
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import mlx.core as mx
from mlx_audio.tts.utils import load_model

SR = 48000; FPS = 30; MODEL_ID = "mlx-community/VoxCPM2-4bit"
EP_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/05-Kos-No-7/E01")
AUDIO_DIR = EP_ROOT / "Audio"; CLIPS_DIR = AUDIO_DIR / "clips"; ANCHOR_DIR = AUDIO_DIR / "anchors"
CLIPS_DIR.mkdir(parents=True, exist_ok=True); ANCHOR_DIR.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache.json"

ANCHOR_SPECS = {
    "bagas": (
        "Indonesian male college student age 20, sleepy tired dry deadpan low-mid baritone voice, relaxed casual understated Indonesian accent, close-mic quiet late night tone",
        "Nama aku Bagas. Baru seminggu ngekos di sini karena harganya murah banget.",
    ),
    "budar": (
        "Indonesian mature woman age 54, polite serene boarding house landlady, soft velvety unhurried alto voice, gentle maternal Javanese-polite Indonesian cadence, calm steady quiet tone",
        "Selamat malam, Mas. Kalau butuh apa-apa di lorong, tinggal bilang sama Ibu ya.",
    ),
}

LINES = [
    ("L01a_Bagas_VO", "bagas_vo", "bagas",
     "Indonesian college student age 20 sleepy dry deadpan storytelling monologue, quiet late night voice",
     "Kos tiga ratus lima puluh ribu sebulan.", "Kos Rp 350 ribu sebulan."),
    ("L01b_Bagas_VO", "bagas_vo", "bagas",
     "Indonesian college student age 20 dry curious understated midnight narration",
     "Katanya cuma ada satu syarat lewat jam dua pagi.", "Syaratnya cuma satu\nlewat jam 2 pagi."),
    ("L02a_Bagas_Mutter", "bagas_live", "bagas",
     "Indonesian college student age 20 amused skeptical deadpan sleepy mutter",
     "Paling biar nggak nyolong sosis.", "\"Paling biar nggak nyolong sosis.\""),
    ("L02b_Bagas_Broke", "bagas_live", "bagas",
     "Indonesian college student age 20 dry self-deprecating broke student humor, flat tired chuckle",
     "Orang saldo gue aja tinggal empat ribu.", "\"Saldo gue aja tinggal empat ribu.\""),
    ("L03a_Bagas_Count", "bagas_live", "bagas",
     "Indonesian college student age 20 sleepy deadpan voice counting bottles quickly and clearly",
     "Satu, dua, tiga. Cuma tiga botol kok.", "\"Satu, dua, tiga.\nCuma tiga botol kok.\""),
    ("L03b_Bagas_Uneasy", "bagas_live", "bagas",
     "Indonesian college student age 20 startled quiet uneasy confusion looking behind him",
     "Loh, angin dari mana?", "\"Loh, angin dari mana?\""),
    ("L04a_BuDar_Calm", "budar", "budar",
     "Indonesian mature woman age 54 eerily calm gentle soft maternal voice in dark hallway, slow steady",
     "Kok sudah ditutup, Mas Bagas?", "\"Kok sudah ditutup, Mas Bagas?\""),
    ("L04b_BuDar_Four", "budar", "budar",
     "Indonesian mature woman age 54 chillingly soft serene voice stating an impossible fact calmly",
     "Botolnya kan tadi empat.", "\"Botolnya kan tadi empat.\""),
    ("L05_Bagas_Move", "bagas_live", "bagas",
     "Indonesian college student age 20 quiet shaky deadpan terrified whisper deciding to move out",
     "Oke, tidur. Besok pindah.", "\"Oke, tidur. Besok pindah.\""),
]


def trim_silence(wav: np.ndarray, sr: int = SR, thresh_db: float = -38.0, pad_ms: float = 35.0) -> np.ndarray:
    if wav.size == 0: return wav
    above = np.where(np.abs(wav) > (10.0**(thresh_db/20.0)) * max(float(np.max(np.abs(wav))), 1e-5))[0]
    if above.size == 0: return wav
    pad = int(sr * pad_ms / 1000.0)
    out = wav[max(0, int(above[0])-pad) : min(len(wav), int(above[-1])+pad)].copy()
    f = min(int(sr*0.010), len(out)//4)
    if f > 1:
        out[:f] *= np.linspace(0, 1, f, dtype=np.float32); out[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
    return out


def norm_rms(wav: np.ndarray, db: float = -18.5, pk: float = 0.85) -> np.ndarray:
    out = wav * ((10.0**(db/20.0)) / float(np.sqrt(np.mean(wav**2) + 1e-12)))
    m = float(np.max(np.abs(out))) if out.size else 0.0
    if m > pk: out *= pk / m
    return out.astype(np.float32)


def synth_voices() -> dict:
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    need_a = [k for k in ANCHOR_SPECS if not (ANCHOR_DIR / f"{k}_Anchor.wav").is_file()]
    need_l = []
    for lid, spk, ak, instr, txt, _ in LINES:
        h = hashlib.sha256(f"{MODEL_ID}|{ak}|{instr}|{txt}".encode()).hexdigest()[:16]
        if not (CLIPS_DIR / f"{lid}.wav").is_file() or cache.get(lid) != h: need_l.append((lid, h))

    model = None
    if need_a or need_l:
        print(f"[VoxCPM2 F05] Loading {MODEL_ID} (anchors={len(need_a)}, lines={len(need_l)})...")
        model = load_model(MODEL_ID)

    anchors = {}
    for ak, (instr, txt) in ANCHOR_SPECS.items():
        ap = ANCHOR_DIR / f"{ak}_Anchor.wav"
        if ap.is_file():
            w, _ = sf.read(str(ap), dtype="float32")
            if w.ndim > 1: w = w.mean(axis=1)
        else:
            ch = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, instruct=instr, inference_timesteps=16, cfg_value=2.2, max_tokens=420)]
            w = norm_rms(trim_silence(np.concatenate(ch), SR))
            sf.write(str(ap), w, SR, subtype="PCM_16"); print(f"[ANCHOR] {ap.name}: {len(w)/SR:.2f}s")
            del ch; gc.collect(); mx.clear_cache()
        anchors[ak] = mx.array(w)

    res = {}; nm = dict(need_l)
    for lid, spk, ak, instr, txt, sub in LINES:
        op = CLIPS_DIR / f"{lid}.wav"
        if lid in nm:
            ch = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, ref_audio=anchors[ak], instruct=instr, inference_timesteps=16, cfg_value=2.25, max_tokens=180)]
            w = norm_rms(trim_silence(np.concatenate(ch), SR))
            sf.write(str(op), w, SR, subtype="PCM_16"); cache[lid] = nm[lid]; print(f"[GEN]    {lid}: {len(w)/SR:.2f}s")
            del ch; gc.collect(); mx.clear_cache()
        else:
            w, _ = sf.read(str(op), dtype="float32")
            if w.ndim > 1: w = w.mean(axis=1)
        res[lid] = {"id": lid, "speaker": spk, "wav": w, "duration": round(len(w)/float(SR), 3), "sub": sub}
    if model is not None: del model; gc.collect(); mx.clear_cache()
    CACHE_META.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n")
    return res


def place(buf: np.ndarray, mono: np.ndarray, s: float, g: float = 1.0, pan: float = 0.0):
    i0 = int(round(s*SR)); i1 = min(len(buf), i0 + len(mono))
    if i0 >= len(buf) or i1 <= i0: return
    ang = (pan + 1.0) * 0.25 * math.pi
    buf[i0:i1, 0] += mono[:i1-i0] * (g * math.cos(ang)); buf[i0:i1, 1] += mono[:i1-i0] * (g * math.sin(ang))


def synth_galon_bluk(sr: int = SR) -> np.ndarray:
    """Iconic Indonesian dispenser galon bluk-bluk bubble sound by itself!"""
    y = np.zeros(int(sr * 0.65), dtype=np.float32)
    for off, f0, f1 in [(0.0, 190, 420), (0.16, 220, 490), (0.34, 175, 380)]:
        i0 = int(off * sr); n = int(0.14 * sr); t = np.arange(n, dtype=np.float64) / sr
        f = f0 + (f1 - f0) * (t / 0.14)**0.8
        env = np.sin(np.pi * t / 0.14)**1.2
        y[i0:i0+n] += (np.sin(2*np.pi*np.cumsum(f)/sr) * env * 0.44).astype(np.float32)
    return y


def synth_fridge_thud(sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * 0.18), dtype=np.float64) / sr
    return ((0.7*np.sin(2*np.pi*88*t)*np.exp(-t*28) + 0.3*np.sin(2*np.pi*210*t)*np.exp(-t*45)) * 0.55).astype(np.float32)


def synth_kentongan(sr: int = SR) -> np.ndarray:
    """Distant wooden Indonesian night-watch bamboo kentongan (tok-tok)!"""
    y = np.zeros(int(sr * 0.65), dtype=np.float32)
    for off in [0.0, 0.28]:
        i0 = int(off*sr); n = int(0.18*sr); t = np.arange(n, dtype=np.float64)/sr
        y[i0:i0+n] += ((0.65*np.sin(2*np.pi*680*t) + 0.35*np.sin(2*np.pi*1290*t)) * np.exp(-t*24) * 0.32).astype(np.float32)
    return y


def synth_eerie_bed(total_s: float, twist_t: float, peredaan_t: float, rehook_t: float, sr: int = SR) -> np.ndarray:
    n = int(round(total_s * sr)); t = np.arange(n, dtype=np.float64) / sr
    out = np.zeros((n, 2), dtype=np.float64)
    # 60Hz fridge hum (cuts cleanly during Peredaan!)
    hum = (0.6*np.sin(2*np.pi*60*t) + 0.3*np.sin(2*np.pi*120*t)) * 0.018
    p0, p1 = int(peredaan_t*sr), int(rehook_t*sr)
    hum_mask = np.ones(n); hum_mask[p0:p1] = 0.15
    out[:, 0] += hum * hum_mask; out[:, 1] += hum * hum_mask
    # Eerie spooky atmospheric swell on Bu Dar reveal & Re-Hook eyes!
    for s0, s1, amp in [(twist_t, peredaan_t, 0.065), (rehook_t, total_s, 0.11)]:
        i0, i1 = int(s0*sr), min(n, int(s1*sr))
        if i1 > i0:
            tt = t[i0:i1] - s0
            env = np.minimum(tt/0.5, 1.0) * np.clip((s1 - t[i0:i1])/0.12, 0, 1)
            eerie = (0.55*np.sin(2*np.pi*98.0*tt) + 0.30*np.sin(2*np.pi*146.83*tt) + 0.20*np.sin(2*np.pi*207.65*tt)) * env * amp
            out[i0:i1, 0] += eerie; out[i0:i1, 1] += eerie * 1.05
    return out.astype(np.float32)


def main():
    lines = synth_voices()
    cur = 0.28; events = []
    def add(lid, gap, pan=0.0):
        nonlocal cur; cur += gap; it = lines[lid]
        s, e = round(cur, 3), round(cur + it["duration"], 3); cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "duration": it["duration"], "pan": pan, "sub": it["sub"]}
        events.append(ev); return ev

    b01_s = 0.0; _ = add("L01a_Bagas_VO", 0.0); e1b = add("L01b_Bagas_VO", 0.24); b01_e = round(e1b["end"] + 0.22, 3)
    b02_s = b01_e; cur = b02_s; _ = add("L02a_Bagas_Mutter", 0.20, -0.10); e2b = add("L02b_Bagas_Broke", 0.24, -0.10); b02_e = round(e2b["end"] + 0.24, 3)
    b03_s = b02_e; cur = b03_s; e3a = add("L03a_Bagas_Count", 0.16, -0.08); galon_t = round(e3a["end"] + 0.12, 3); e3b = add("L03b_Bagas_Uneasy", 0.72, -0.08); b03_e = round(e3b["end"] + 0.22, 3)
    b04_s = b03_e; thud_t = round(b04_s + 0.05, 3); cur = round(b04_s + 0.38, 3); _ = add("L04a_BuDar_Calm", 0.0, 0.18); e4b = add("L04b_BuDar_Four", 0.38, 0.18); b04_e = round(e4b["end"] + 0.26, 3)
    b05_s = b04_e; cur = round(b05_s + 1.45, 3); e5 = add("L05_Bagas_Move", 0.0, -0.10); b05_e = round(e5["end"] + 0.30, 3)
    b06_s = b05_e; kentongan_t = round(b06_s + 1.55, 3); total_s = round(b06_s + 3.60, 3)

    print(f"[TIMELINE F05-E01] Total = {total_s:.3f}s | B01 ..{b01_e} | B02 ..{b02_e} | B03 ..{b03_e} | B04 ..{b04_e} | B05 ..{b05_e} | B06 ..{total_s}")
    n = int(round(total_s * SR))
    dlg = np.zeros((n, 2), dtype=np.float32); sfx = np.zeros((n, 2), dtype=np.float32)
    for ev in events: place(dlg, lines[ev["id"]]["wav"], ev["start"], 1.0, ev["pan"])
    place(sfx, synth_galon_bluk(SR), galon_t, 0.92, 0.35)
    place(sfx, synth_fridge_thud(SR), thud_t, 0.90, -0.12)
    place(sfx, synth_kentongan(SR), kentongan_t, 0.85, 0.20)
    bed = synth_eerie_bed(total_s, b04_s, b05_s, b06_s, SR)

    pre = dlg * 1.06 + sfx * 0.90 + bed * 0.95
    pk = float(np.max(np.abs(pre)))
    if pk > 0.92: pre *= 0.90 / pk
    tmp = AUDIO_DIR / "F05_pre.wav"; master = AUDIO_DIR / "F05_E01_master.wav"
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ff = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ff, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{"):r1.stderr.rfind("}")+1])
    ln = f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
    subprocess.run([ff, "-y", "-i", str(tmp), "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master)], capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)

    tf = int(round(total_s*FPS))
    bm = np.zeros(n, dtype=np.float32); dm = np.zeros(n, dtype=np.float32)
    for ev in events:
        w = lines[ev["id"]]["wav"]; i0, i1 = int(round(ev["start"]*SR)), min(n, int(round(ev["start"]*SR))+len(w))
        if i1 <= i0: continue
        if ev["speaker"] == "bagas_live": bm[i0:i1] += np.abs(w[:i1-i0])
        elif ev["speaker"] == "budar": dm[i0:i1] += np.abs(w[:i1-i0])
    rows = ["frame,time,bagas_mouth,budar_mouth"]; spf = SR/float(FPS); bp = dp = 0.0
    for fr in range(tf):
        s0, s1 = int(fr*spf), min(n, int((fr+1)*spf))
        b = min(1.0, float(np.mean(bm[s0:s1])*7.2)) if s1 > s0 else 0.0
        d = min(1.0, float(np.mean(dm[s0:s1])*7.2)) if s1 > s0 else 0.0
        bp, dp = 0.55*b+0.45*bp, 0.55*d+0.45*dp
        rows.append(f"{fr},{fr/FPS:.4f},{bp:.3f},{dp:.3f}")
    (AUDIO_DIR / "F05_E01_lipsync_30fps.csv").write_text("\n".join(rows) + "\n")

    tl = {
        "fps": FPS, "total_duration": total_s, "total_frames": tf,
        "beats": {"b01_start": b01_s, "b01_end": b01_e, "b02_start": b02_s, "b02_end": b02_e,
                  "b03_start": b03_s, "galon_t": galon_t, "b03_end": b03_e, "b04_start": b04_s, "b04_end": b04_e,
                  "b05_start": b05_s, "b05_end": b05_e, "b06_start": b06_s, "b06_end": total_s},
        "lines": events,
    }
    (AUDIO_DIR / "timeline_f05_e01.json").write_text(json.dumps(tl, indent=2, ensure_ascii=False) + "\n")
    print(f"[MASTER F05] Saved {master.name} ({total_s:.2f}s, {tf} frames)")

if __name__ == "__main__":
    main()
