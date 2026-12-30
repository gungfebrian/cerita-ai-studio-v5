#!/usr/bin/env python3
"""
Unified VoxCPM2-4bit 48 kHz Audio Generator for 3 Brand-New Stock Concepts:
- F06: Warung Jam 2 Pagi (Nadia + Mas Agung — brand new voices!)
- F07: Lift Lantai 13 (Reza + Interkom Lift — brand new voices!)
- F08: Titip Kopi Mantan (Clara + Bara + Fajar — brand new voices!)
Zero '...' ellipses, dynamic max_tokens, SHA-256 cache, -15.0 LUFS stereo masters.
"""
import gc, hashlib, json, math, shutil, subprocess, time
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import mlx.core as mx
from mlx_audio.tts.utils import load_model

SR = 48000; FPS = 30; MODEL_ID = "mlx-community/VoxCPM2-4bit"
ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Stok-Konsep-Baru-HD")
AUDIO_DIR = ROOT / "Audio"
CLIPS_DIR = AUDIO_DIR / "clips"
ANCHOR_DIR = AUDIO_DIR / "anchors"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)
ANCHOR_DIR.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache.json"

# Brand-new unique voice anchors (ZERO reuse from any earlier film!)
NEW_ANCHORS = {
    "nadia": ("Indonesian young woman age 23 soft tired sincere Jakarta conversational voice, gentle natural diction",
              "Malam ini capek banget rasanya, aku cuma pengen duduk sebentar sambil makan hangat."),
    "agung": ("Indonesian friendly warm man age 38 gentle Javanese-Indonesian street food vendor voice, deep kind cheerful tone",
              "Silakan duduk dulu Mbak, mau pesan mi rebus telur sama es teh manis hangat?"),
    "reza": ("Indonesian young man age 27 crisp tense Jakarta corporate auditor voice, slightly breathless midnight focus",
             "Sudah hampir tengah malam, tinggal satu berkas lagi beres terus aku langsung pulang."),
    "interkom": ("Indonesian woman age 30 calm eerie robotic-polite elevator announcer voice, steady measured neutral pitch",
                 "Pintu terbuka. Harap perhatikan langkah Anda saat keluar dari ruang lift."),
    "clara": ("Indonesian young woman age 24 sharp confident witty South Jakarta deadpan voice, crisp clear diction",
              "Santai aja, aku nggak suka ribut di tempat umum, cukup bikin dia ingat sendiri."),
    "bara": ("Indonesian young man age 26 smug casual cocky South Jakarta guy voice, slightly pretentious relaxed tone",
             "Iya santai aja, tempat kopi di sini memang langganan aku tiap akhir pekan."),
    "fajar": ("Indonesian young man age 25 cheerful witty friendly Jakarta barista voice, bright energetic smile",
              "Siap Kak! Pesanannya langsung aku buatin sekarang, tunggu sebentar ya."),
}

# (id, speaker, anchor_key, instruct, text, sub, fx)
FILM_LINES = {
    "F06": [
        ("F06_01_NadiaVO", "charA_vo", "nadia",
         "Indonesian young woman age 23 quiet tired relatable midnight internal monologue, soft vulnerable Jakarta tone",
         "Jam dua pagi, aku cuma mau makan Indomie sambil nangis pelan.",
         "Jam 2 pagi, aku cuma mau makan\nIndomie sambil nangis pelan.", None),
        ("F06_02_NadiaVO", "charA_vo", "nadia",
         "Indonesian young woman age 23 sad soft defeated internal monologue looking at a resignation letter",
         "Surat resign udah di tangan, tapi rasanya belum siap pulang.",
         "Surat resign udah di tangan,\ntapi rasanya belum siap pulang.", None),
        ("F06_03a_Agung", "charB", "agung",
         "Indonesian warm kind man age 38 friendly Javanese-Indonesian food stall owner speaking gently with a warm smile",
         "Mbak, yang duduk di kursi itu kemarin malam juga bawa surat resign.",
         "\"Mbak, yang duduk di situ kemarin\njuga bawa surat resign.\"", None),
        ("F06_03b_Agung", "charB", "agung",
         "Indonesian warm kind man age 38 cheerful comforting storytelling voice giving sincere hope",
         "Tadi sore dia balik lagi bawa traktiran. Katanya keterima kerjaan yang jauh lebih baik.",
         "\"Tadi sore dia balik bawa traktiran.\nKeterima kerjaan yang lebih baik.\"", None),
        ("F06_04_Nadia", "charA", "nadia",
         "Indonesian young woman age 23 surprised soft touched small laugh through tears, grateful warm relief",
         "Serius, Mas? Makasih banyak ya, Mas.",
         "\"Serius, Mas?\nMakasih banyak ya, Mas.\"", None),
        ("F06_05_Agung", "charB", "agung",
         "Indonesian warm man age 38 playful cheeky smiling warm banter",
         "Sama-sama, Mbak. Tapi baca catatan di kotak tisu dulu ya.",
         "\"Sama-sama, Mbak. Tapi baca catatan\ndi kotak tisu dulu ya.\"", None),
    ],
    "F07": [
        ("F07_01_RezaVO", "charA_vo", "reza",
         "Indonesian young man age 27 tense hushed suspenseful midnight internal monologue inside an empty elevator",
         "Gedung kantorku nggak punya lantai tiga belas. Tapi malam ini, tombolnya nyala sendiri.",
         "Kantorku nggak punya lantai 13.\nTapi malam ini, tombolnya nyala sendiri.", None),
        ("F07_02_RezaVO", "charA_vo", "reza",
         "Indonesian young man age 27 anxious nervous hushed internal monologue watching floor numbers climb",
         "Aku udah tekan tombol buka berkali-kali, tapi liftnya malah terus naik.",
         "Udah tekan tombol buka berkali-kali,\ntapi liftnya malah terus naik.", None),
        ("F07_03_Interkom", "interkom", "interkom",
         "Indonesian woman age 30 calm eerie polite elevator voice announcement, slow chilling clear diction",
         "Selamat datang di Lantai Tiga Belas. Mohon tinggalkan satu penyesalan yang paling ingin Anda ulang.",
         "🔊 \"Selamat datang di Lantai 13.\nTinggalkan satu penyesalan Anda.\"", "intercom"),
        ("F07_04_Reza", "charA", "reza",
         "Indonesian young man age 27 frightened breathless quiet stammering whisper talking to himself",
         "Ini pasti cuma error. Nggak mungkin ada lantai tiga belas.",
         "\"Ini pasti cuma error.\nNggak mungkin ada lantai 13.\"", None),
        ("F07_05_RezaVO", "charA_vo", "reza",
         "Indonesian young man age 27 shocked terrified quiet realization reading an impossible text message",
         "Tiba-tiba masuk pesan dari nomorku sendiri, dikirim sepuluh menit dari masa depan.",
         "Masuk pesan dari nomorku sendiri,\ndari 10 menit di masa depan.", None),
    ],
    "F08": [
        ("F08_01_ClaraVO", "charA_vo", "clara",
         "Indonesian young woman age 24 amused sarcastic sharp South Jakarta internal monologue, cool confident pace",
         "Mantan aku sok nggak kenal pas ketemu di kedai kopi, padahal dia lagi sama pacar barunya.",
         "Mantan sok nggak kenal di kedai kopi,\npadahal lagi sama pacar barunya.", None),
        ("F08_02_Bara", "charC", "bara",
         "Indonesian young man age 26 smug casual cocky ordering coffee pretentiously without looking around",
         "Mas, dua es latte ya. Pake susu oat, jangan terlalu manis.",
         "\"Mas, dua es latte ya.\nPake susu oat.\"", None),
        ("F08_03_Clara", "charA", "clara",
         "Indonesian young woman age 24 calm cool sly deadpan smiling voice leaning over the espresso counter",
         "Mas, kopinya dia aku yang bayarin ya. Tolong tulis di gelasnya: lunas sama utang tiga juta kemarin.",
         "\"Kopinya dia aku bayarin. Tulis di gelasnya:\nlunas sama utang 3 juta kemarin.\"", None),
        ("F08_04_Fajar", "charB", "fajar",
         "Indonesian young man age 25 delighted cheeky barista holding back a laugh, enthusiastic bright tone",
         "Siap, Mbak! Langsung aku tulis gede-gede biar jelas.",
         "\"Siap, Mbak!\nLangsung aku tulis gede-gede.\"", None),
        ("F08_05_Fajar", "charB", "fajar",
         "Indonesian young man age 25 loud cheerful clear cafe barista calling out an order across the whole coffee shop",
         "Atas nama Mas Bara! Kopinya udah dibayarin mantan, sekalian lunas utang tiga jutanya ya!",
         "\"ATAS NAMA MAS BARA! Kopinya dibayarin\nmantan, sekalian lunas utang 3 jutanya!\"", None),
    ],
}


def trim_sil(wav: np.ndarray, sr: int = SR, thresh_db: float = -38.0, pad_ms: float = 35.0) -> np.ndarray:
    if wav.size == 0: return wav
    ab = np.where(np.abs(wav) > (10.0**(thresh_db/20.0)) * max(float(np.max(np.abs(wav))), 1e-5))[0]
    if ab.size == 0: return wav
    p = int(sr*pad_ms/1000.0)
    out = wav[max(0, int(ab[0])-p) : min(len(wav), int(ab[-1])+p)].copy()
    f = min(int(sr*0.010), len(out)//4)
    if f > 1:
        out[:f] *= np.linspace(0, 1, f, dtype=np.float32); out[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
    return out


def norm_rms(wav: np.ndarray, db: float = -18.2, pk: float = 0.86) -> np.ndarray:
    out = wav * ((10.0**(db/20.0)) / float(np.sqrt(np.mean(wav**2) + 1e-12)))
    m = float(np.max(np.abs(out))) if out.size else 0.0
    if m > pk: out *= pk / m
    return out.astype(np.float32)


def intercom_fx(wav: np.ndarray, sr: int = SR) -> np.ndarray:
    sos = signal.butter(4, [420.0, 3200.0], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfiltfilt(sos, wav.astype(np.float64))
    # Subtle metallic elevator box echo (28 ms)
    d = int(0.028 * sr)
    echo = np.zeros_like(y)
    if len(y) > d: echo[d:] = y[:-d] * 0.24
    y = np.tanh((y + echo) * 1.35) / 1.25
    return norm_rms(y.astype(np.float32), db=-19.0, pk=0.80)


def synth_all() -> dict:
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    all_items = [it for f in ("F06", "F07", "F08") for it in FILM_LINES[f]]
    need_anchors = [k for k in NEW_ANCHORS if not (ANCHOR_DIR / f"{k}_anchor.wav").is_file()]
    need_lines = []
    for lid, spk, ak, instr, txt, sub, fx in all_items:
        h = hashlib.sha256(f"{MODEL_ID}|{ak}|{instr}|{txt}|{fx}".encode()).hexdigest()[:16]
        if not (CLIPS_DIR / f"{lid}.wav").is_file() or cache.get(lid) != h:
            need_lines.append((lid, h))

    model = None
    if need_anchors or need_lines:
        t0 = time.perf_counter()
        print(f"[VoxCPM2 Stok] Loading {MODEL_ID} ({len(need_anchors)} new anchors, {len(need_lines)} lines)...")
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2 Stok] Loaded in {time.perf_counter()-t0:.2f}s")

    anchors = {}
    for k, (instr, txt) in NEW_ANCHORS.items():
        ap = ANCHOR_DIR / f"{k}_anchor.wav"
        if k in need_anchors:
            ch = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, instruct=instr, inference_timesteps=16, cfg_value=2.2, max_tokens=260)]
            w = norm_rms(trim_sil(np.concatenate(ch), SR), db=-18.5)
            sf.write(str(ap), w, SR, subtype="PCM_16")
            print(f"[ANCHOR] {k}: {len(w)/SR:.2f}s")
            del ch; gc.collect(); mx.clear_cache()
        else:
            w, _ = sf.read(str(ap), dtype="float32")
            if w.ndim > 1: w = w.mean(axis=1)
        anchors[k] = mx.array(w)

    out = {}; nm = dict(need_lines)
    for lid, spk, ak, instr, txt, sub, fx in all_items:
        op = CLIPS_DIR / f"{lid}.wav"
        if lid in nm:
            ct0 = time.perf_counter()
            mtok = max(115, min(360, int(len(txt.split()) * 26 + 65)))
            ch = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, ref_audio=anchors[ak], instruct=instr, inference_timesteps=16, cfg_value=2.25, max_tokens=mtok)]
            w = trim_sil(np.concatenate(ch), SR)
            w = intercom_fx(w, SR) if fx == "intercom" else norm_rms(w, db=-18.2)
            sf.write(str(op), w, SR, subtype="PCM_16")
            cache[lid] = nm[lid]
            print(f"[GEN]   {lid}: {len(w)/SR:.2f}s ({time.perf_counter()-ct0:.2f}s)")
            del ch; gc.collect(); mx.clear_cache()
        else:
            w, _ = sf.read(str(op), dtype="float32")
            if w.ndim > 1: w = w.mean(axis=1)
            print(f"[CACHE] {lid}: {len(w)/SR:.2f}s")
        out[lid] = {"id": lid, "speaker": spk, "wav": w, "duration": round(len(w)/float(SR), 3), "sub": sub, "fx": fx}

    if model is not None: del model; gc.collect(); mx.clear_cache()
    CACHE_META.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n")
    return out


def place(buf: np.ndarray, mono: np.ndarray, s: float, g: float = 1.0, pan: float = 0.0):
    i0 = int(round(s*SR)); i1 = min(len(buf), i0 + len(mono))
    if i0 >= len(buf) or i1 <= i0: return
    ang = (pan + 1.0) * 0.25 * math.pi
    buf[i0:i1, 0] += mono[:i1-i0] * (g * math.cos(ang)); buf[i0:i1, 1] += mono[:i1-i0] * (g * math.sin(ang))


def s_ding(f=1318.5):
    t = np.arange(int(SR*1.2), dtype=np.float64)/SR
    return ((0.65*np.sin(2*np.pi*f*t) + 0.30*np.sin(2*np.pi*f*2.0*t))*np.minimum(t/0.005,1)*np.exp(-t*3.2)*0.45).astype(np.float32)

def s_ping():
    t = np.arange(int(SR*0.35), dtype=np.float64)/SR
    return ((0.6*np.sin(2*np.pi*1760*t) + 0.4*np.sin(2*np.pi*2637*t))*np.minimum(t/0.004,1)*np.exp(-t*12.0)*0.42).astype(np.float32)

def s_sub(dur=1.2):
    t = np.arange(int(SR*dur), dtype=np.float64)/SR
    return (np.sin(2*np.pi*np.cumsum(62*np.exp(-t*0.8)+36)/SR)*np.minimum(t/0.02,1)*np.exp(-t*2.4)*0.45).astype(np.float32)

def s_sizzle(dur=1.4):
    n = int(SR*dur); t = np.arange(n, dtype=np.float64)/SR
    sos = signal.butter(3, [1400, 7200], btype="bandpass", fs=SR, output="sos")
    nz = signal.sosfilt(sos, np.random.default_rng(6).normal(0, 1, size=n))
    return (nz * np.sin(np.pi*np.clip(t/dur, 0, 1)) * 0.14).astype(np.float32)

def s_bed(total_s: float, mode: str) -> np.ndarray:
    n = int(round(total_s*SR)); t = np.arange(n, dtype=np.float64)/SR
    out = np.zeros((n, 2), dtype=np.float64)
    rng = np.random.default_rng(101 if mode=="warm" else (202 if mode=="suspense" else 303))
    if mode == "warm":
        # Warm midnight acoustic guitar + distant quiet night air
        amb = signal.sosfilt(signal.butter(2, [120, 900], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, size=n)) * 0.018
        out[:, 0] += amb; out[:, 1] += amb
        chords = [[261.6, 329.6, 392.0, 493.9], [174.6, 220.0, 261.6, 329.6], [196.0, 246.9, 293.7, 392.0], [220.0, 261.6, 329.6, 392.0]]
        cur = 0.1; idx = 0
        while cur < total_s - 0.1:
            nf = chords[(idx//8)%4][idx%4]; i0 = int(cur*SR); nn = min(int(1.1*SR), n-i0)
            if nn > 100:
                tt = np.arange(nn, dtype=np.float64)/SR
                pl = (0.7*np.sin(2*np.pi*nf*tt) + 0.2*np.sin(4*np.pi*nf*tt)*np.exp(-tt*4))*np.minimum(tt/0.01,1)*np.exp(-tt*3.4)*0.072
                out[i0:i0+nn, 0] += pl; out[i0:i0+nn, 1] += pl
            cur += 0.38; idx += 1
    elif mode == "suspense":
        # Low eerie elevator hum (55 Hz + subtle 110 Hz + eerie drone pulse)
        hum = (0.55*np.sin(2*np.pi*55*t) + 0.25*np.sin(2*np.pi*110*t) + 0.18*np.sin(2*np.pi*164.8*t)*(0.5+0.5*np.sin(2*np.pi*0.25*t))) * 0.060
        air = signal.sosfilt(signal.butter(2, [180, 1200], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, size=n)) * 0.018
        out[:, 0] += hum + air; out[:, 1] += hum*0.96 + air
    else:
        # Upbeat snappy South Jakarta lo-fi jazz chords + crisp rim-click groove!
        amb = signal.sosfilt(signal.butter(2, [200, 1600], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, size=n)) * 0.016
        out[:, 0] += amb; out[:, 1] += amb
        chords = [[293.7, 349.2, 440.0, 523.3], [196.0, 246.9, 293.7, 349.2], [261.6, 329.6, 392.0, 493.9], [220.0, 261.6, 329.6, 392.0]]
        cur = 0.05; idx = 0
        while cur < total_s - 0.1:
            nf = chords[(idx//4)%4][idx%4]; i0 = int(cur*SR); nn = min(int(0.65*SR), n-i0)
            if nn > 80:
                tt = np.arange(nn, dtype=np.float64)/SR
                ep = (0.75*np.sin(2*np.pi*nf*tt) + 0.18*np.sin(6*np.pi*nf*tt)*np.exp(-tt*8))*np.minimum(tt/0.008,1)*np.exp(-tt*4.5)*0.070
                out[i0:i0+nn, 0] += ep; out[i0:i0+nn, 1] += ep
            cur += 0.28; idx += 1
    return out.astype(np.float32)


def finish_film(fid: str, events: list, lines: dict, total_s: float, sfx_list: list, bed_mode: str, beats: dict):
    n = int(round(total_s*SR))
    dlg = np.zeros((n, 2), dtype=np.float32); sfx = np.zeros((n, 2), dtype=np.float32)
    for ev in events: place(dlg, lines[ev["id"]]["wav"], ev["start"], 1.0, ev["pan"])
    for snd, ts, g, pan in sfx_list: place(sfx, snd, ts, g, pan)
    bed = s_bed(total_s, bed_mode)

    env = np.abs(dlg[:, 0]) + np.abs(dlg[:, 1])
    k = np.ones(int(SR*0.14), dtype=np.float32)/int(SR*0.14)
    duck = np.convolve(np.where(np.convolve(env, k, mode="same") > 0.015, 0.54, 1.0).astype(np.float32), k, mode="same")
    pre = dlg*1.06 + sfx*0.90 + (bed*duck[:, None])*0.90
    pk = float(np.max(np.abs(pre)))
    if pk > 0.92: pre *= 0.90/pk

    tmp = AUDIO_DIR / f"{fid}_pre.wav"; master = AUDIO_DIR / f"{fid}_master.wav"
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ff = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ff, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{"):r1.stderr.rfind("}")+1])
    ln = f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
    subprocess.run([ff, "-y", "-i", str(tmp), "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master)], capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)

    tf = int(round(total_s*FPS))
    a_m = np.zeros(n, dtype=np.float32); b_m = np.zeros(n, dtype=np.float32); c_m = np.zeros(n, dtype=np.float32)
    for ev in events:
        w = lines[ev["id"]]["wav"]; i0, i1 = int(round(ev["start"]*SR)), min(n, int(round(ev["start"]*SR))+len(w))
        if i1 <= i0: continue
        if ev["speaker"] == "charA": a_m[i0:i1] += np.abs(w[:i1-i0])
        elif ev["speaker"] == "charB": b_m[i0:i1] += np.abs(w[:i1-i0])
        elif ev["speaker"] in ("charC", "interkom"): c_m[i0:i1] += np.abs(w[:i1-i0])
    rows = ["frame,time,charA_mouth,charB_mouth,charC_mouth"]; spf = SR/float(FPS); ap = bp = cp = 0.0
    for fr in range(tf):
        s0, s1 = int(fr*spf), min(n, int((fr+1)*spf))
        av = min(1, float(np.mean(a_m[s0:s1])*7.2)) if s1 > s0 else 0
        bv = min(1, float(np.mean(b_m[s0:s1])*7.2)) if s1 > s0 else 0
        cv = min(1, float(np.mean(c_m[s0:s1])*7.2)) if s1 > s0 else 0
        ap, bp, cp = 0.55*av+0.45*ap, 0.55*bv+0.45*bp, 0.55*cv+0.45*cp
        rows.append(f"{fr},{fr/FPS:.4f},{ap:.3f},{bp:.3f},{cp:.3f}")
    (AUDIO_DIR / f"lipsync_{fid}.csv").write_text("\n".join(rows) + "\n")
    tl = {"episode": fid, "fps": FPS, "total_duration": total_s, "total_frames": tf, "beats": beats, "lines": events}
    (AUDIO_DIR / f"timeline_{fid}.json").write_text(json.dumps(tl, indent=2, ensure_ascii=False) + "\n")
    print(f"[MASTER {fid}] Saved {master.name} ({total_s:.2f}s, {tf} frames)")


def main():
    lines = synth_all()

    # --- F06: WARUNG JAM 2 PAGI ---
    cur = 0.25; ev6 = []
    def a6(lid, gap, pan=0.0):
        nonlocal cur; cur += gap; it = lines[lid]; s, e = round(cur, 3), round(cur+it["duration"], 3); cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "pan": pan, "sub": it["sub"]}; ev6.append(ev); return ev
    e1 = a6("F06_01_NadiaVO", 0.0); e2 = a6("F06_02_NadiaVO", 0.25); b1e = round(e2["end"]+0.25, 3)
    cur = b1e; _ = a6("F06_03a_Agung", 0.20, 0.14); e3b = a6("F06_03b_Agung", 0.30, 0.14); b2e = round(e3b["end"]+0.24, 3)
    cur = b2e; e4 = a6("F06_04_Nadia", 0.16, -0.14); e5 = a6("F06_05_Agung", 0.26, 0.14); note_t = round(e5["end"]+0.25, 3); tot6 = round(note_t+2.50, 3)
    sfx6 = [(s_sizzle(1.4), 0.3, 0.8, 0.2), (s_ping(), note_t, 0.65, 0.0)]
    finish_film("F06", ev6, lines, tot6, sfx6, "warm", {"b01_end": b1e, "b02_end": b2e, "note": note_t, "end": tot6})

    # --- F07: LIFT LANTAI 13 ---
    cur = 0.25; ev7 = []
    def a7(lid, gap, pan=0.0):
        nonlocal cur; cur += gap; it = lines[lid]; s, e = round(cur, 3), round(cur+it["duration"], 3); cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "pan": pan, "sub": it["sub"]}; ev7.append(ev); return ev
    e1 = a7("F07_01_RezaVO", 0.0); e2 = a7("F07_02_RezaVO", 0.24); ding_t = round(e2["end"]+0.20, 3)
    cur = round(ding_t+0.65, 3); e3 = a7("F07_03_Interkom", 0.0, 0.0); b2e = round(e3["end"]+0.24, 3)
    cur = b2e; e4 = a7("F07_04_Reza", 0.16, 0.0); ping_t = round(e4["end"]+0.24, 3)
    cur = round(ping_t+0.22, 3); e5 = a7("F07_05_RezaVO", 0.0, 0.0); phone_cu = round(e5["end"]+0.20, 3); tot7 = round(phone_cu+2.55, 3)
    sfx7 = [(s_ding(), ding_t, 0.90, 0.0), (s_sub(), ding_t+0.15, 0.85, 0.0), (s_ping(), ping_t, 0.90, 0.0), (s_sub(), phone_cu, 0.88, 0.0)]
    finish_film("F07", ev7, lines, tot7, sfx7, "suspense", {"ding": ding_t, "b02_end": b2e, "ping": ping_t, "phone_cu": phone_cu, "end": tot7})

    # --- F08: TITIP KOPI MANTAN ---
    cur = 0.25; ev8 = []
    def a8(lid, gap, pan=0.0):
        nonlocal cur; cur += gap; it = lines[lid]; s, e = round(cur, 3), round(cur+it["duration"], 3); cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "pan": pan, "sub": it["sub"]}; ev8.append(ev); return ev
    e1 = a8("F08_01_ClaraVO", 0.0); b1e = round(e1["end"]+0.22, 3)
    cur = b1e; e2 = a8("F08_02_Bara", 0.14, 0.18); b2e = round(e2["end"]+0.22, 3)
    cur = b2e; e3 = a8("F08_03_Clara", 0.18, -0.16); e4 = a8("F08_04_Fajar", 0.22, 0.06); cup_t = round(e4["end"]+0.24, 3)
    cur = cup_t; e5 = a8("F08_05_Fajar", 0.24, 0.06); end_cu = round(e5["end"]+0.20, 3); tot8 = round(end_cu+2.40, 3)
    sfx8 = [(s_ping(), cup_t, 0.80, 0.0), (s_sub(0.8), end_cu, 0.65, 0.0)]
    finish_film("F08", ev8, lines, tot8, sfx8, "cafe", {"b01_end": b1e, "b02_end": b2e, "cup": cup_t, "end_cu": end_cu, "end": tot8})


if __name__ == "__main__":
    main()
