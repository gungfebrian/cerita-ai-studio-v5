#!/usr/bin/env python3
"""
Unified VoxCPM2-4bit 48 kHz Audio Pipeline for the Full 3-Episode Trilogy
01R · Empat Menit (V5 Full-HD): E01, E02, and E03.
- Strictly uses Sari & Bima's user-approved voice anchors.
- ZERO '...' ellipses in any TTS input; real Python silence gaps between crisp clauses!
- Per-line SHA-256 cache (clips/cache.json) so zero redundant compute.
- Produces E01_master.wav, E02_master.wav, E03_master.wav (-15.0 LUFS),
  plus timeline_E01..E03.json and lipsync_E01..E03.csv.
"""
import gc, hashlib, json, math, shutil, subprocess, time
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import mlx.core as mx
from mlx_audio.tts.utils import load_model

SR = 48000; FPS = 30; MODEL_ID = "mlx-community/VoxCPM2-4bit"
PROJECT_ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit")
AUDITION_DIR = PROJECT_ROOT / "Audio" / "Audition-VoxCPM2"
V5_ROOT = PROJECT_ROOT / "Trilogi-HD-V5"
AUDIO_DIR = V5_ROOT / "Audio"
CLIPS_DIR = AUDIO_DIR / "clips"
CLIPS_DIR.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache.json"

SARI_ANCHOR = AUDITION_DIR / "02_Sari_Heartbreak_VoxCPM2.wav"
BIMA_ANCHOR = AUDITION_DIR / "03_Bima_Warm_VoxCPM2.wav"

# Format per line: (id, speaker, anchor, instruct, text, sub, fx)
EP_LINES = {
    "E01": [
        ("E01_01a_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 calm intimate storytelling internal monologue, warm clear natural close-mic",
         "Di kota pesisir ini, isi ulang satu galon air bayarnya bukan uang, tapi ingatan.",
         "Di sini, isi ulang satu galon air\nbayarnya bukan uang, tapi ingatan.", None),
        ("E01_01b_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 soft affectionate wistful internal monologue, natural Jakarta accent",
         "Dan tiap minggu, pacarku selalu rela melupakan aku biar kami tetap punya air.",
         "Tiap minggu, pacarku rela melupakan aku\nbiar kami tetap punya air.", None),
        ("E01_02a_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 warm smiling playful storytelling voice explaining a cute couple habit",
         "Anehnya, habis lupa, dia selalu jatuh cinta lagi. Modusnya selalu pura-pura pinjem pulpen buat tanda tangan struk galon.",
         "Habis lupa, modusnya selalu sama:\npinjem pulpen buat struk galon.", None),
        ("E01_02b_Bima", "bima", "bima",
         "Indonesian young man age 25 warm proud fond smiling conversational banter, relaxed natural Jakarta accent",
         "Rekornya nggak pernah lewat empat menit, kan?",
         "\"Rekornya nggak pernah lewat\nempat menit, kan?\"", None),
        ("E01_03_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 warm confident storytelling voice softening slightly into suspense",
         "Biasanya belum empat menit, dia udah nyamperin aku pinjem pulpen.",
         "Biasanya belum empat menit,\ndia udah nyamperin pinjem pulpen.", None),
        ("E01_04a_Bima", "bima", "bima",
         "Indonesian young man age 25 polite calm stranger talking respectfully and clearly to someone he does not know",
         "Permisi, Mbak Sari? Saya nggak kenal Mbak, tapi di HP saya ada rekaman suara yang nyuruh saya putar ini ke Mbak.",
         "\"Permisi, Mbak Sari? Di HP saya ada\nrekaman suara buat Mbak.\"", None),
        ("E01_04b_Sari", "sari", "sari",
         "Indonesian young woman age 24 surprised quiet uneasy hesitation, soft natural question",
         "Rekaman suara?",
         "\"Rekaman suara?\"", None),
        ("E01_05a_Memo1", "bima_memo", "bima",
         "Indonesian young man age 25 recording a serious quiet voice note, steady crisp natural diction",
         "Sari, ini aku sebelum lupa tadi.",
         "🎙 \"Sari, ini aku sebelum lupa tadi.\"", "phone_memo"),
        ("E01_05b_Memo2", "bima_memo", "bima",
         "Indonesian young man age 25 solemn heavy quiet finality, firm descending statement of heartbreak, NOT a question",
         "Jangan tunggu aku jatuh cinta lagi. Maaf. Kita putus.",
         "🎙 \"Jangan tunggu aku lagi.\nMaaf. Kita putus.\"", "phone_memo"),
        ("E01_05c_Bima", "bima", "bima",
         "Indonesian young man age 25 polite genuinely confused stranger asking an innocent question softly",
         "Maaf, memangnya kita dulu pacaran?",
         "\"Maaf, memangnya kita dulu pacaran?\"", None),
        ("E01_06_Sari", "sari", "sari",
         "Indonesian young woman age 24 soft quiet trembling heartbroken whisper, vulnerable sad disbelief",
         "Kenapa? Padahal baru tadi pagi dia janji.",
         "\"Kenapa? Padahal baru tadi pagi\ndia janji.\"", None),
    ],
    "E02": [
        ("E02_01_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 shocked quiet internal monologue realization, trembling disbelief",
         "Aku kira dia bosan sama aku. Ternyata aku salah besar.",
         "Aku kira dia bosan sama aku.\nTernyata aku salah besar.", None),
        ("E02_02_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 serious tense urgent internal monologue reading a terrifying rule",
         "Kali kesatu sampai sebelas, ingatan masih bisa tumbuh lagi. Tapi kali kedua belas, hilang selamanya.",
         "Kali ke-1 sampai 11 masih bisa balik.\nKali ke-12, hilang selamanya.", None),
        ("E02_03_BimaMemo", "bima_memo", "bima",
         "Indonesian young man age 25 quiet broken vulnerable whisper recording a voice note to protect the woman he loves",
         "Kalau kali ini aku lupa selamanya, kamu bakal capek nungguin orang asing.",
         "🎙 \"Kalau aku lupa selamanya, kamu bakal\ncapek nungguin orang asing.\"", "phone_memo"),
        ("E02_04a_Sari", "sari", "sari",
         "Indonesian young woman age 24 breathless emotional urgent pleading calling out at a bus stop",
         "Bim, tunggu! Kamu mutusin aku bukan karena nggak cinta, kan?",
         "\"Bim, tunggu! Kamu mutusin aku\nbukan karena nggak cinta, kan?\"", None),
        ("E02_04b_Bima", "bima", "bima",
         "Indonesian young man age 25 gentle polite puzzled stranger noticing a strange familiar detail warmly",
         "Maaf, Mbak. Saya beneran nggak ingat. Tapi kenapa pulpen Mbak sama persis kayak gambar di catatan saya?",
         "\"Saya nggak ingat. Tapi kenapa pulpen Mbak\npersis gambar di catatan saya?\"", None),
        ("E02_06_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 soft quiet tearful determination resolving to make a bold choice",
         "Kalau cuma itu caranya, biar aku yang mulai.",
         "Kalau cuma itu caranya,\nbiar aku yang mulai.", None),
    ],
    "E03": [
        ("E03_01_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 calm brave resolved internal monologue standing at the water depot",
         "Kalau dia nggak bisa ingat aku lagi, biar aku yang bikin kita mulai dari nol.",
         "Kalau dia nggak bisa ingat aku,\nbiar kita mulai dari nol.", None),
        ("E03_02_Sari", "sari", "sari",
         "Indonesian young woman age 24 soft warm bittersweet brave smile whispering gently before erasing her memory",
         "Kali ini, biar gantian aku yang jatuh cinta duluan.",
         "\"Kali ini, biar gantian aku\nyang jatuh cinta duluan.\"", None),
        ("E03_04a_Bima", "bima", "bima",
         "Indonesian young man age 25 shy warm polite friendly smile asking a stranger on a coastal bus for a pen",
         "Permisi, Mbak. Boleh pinjem pulpen?",
         "\"Permisi, Mbak.\nBoleh pinjem pulpen?\"", None),
        ("E03_04b_Sari", "sari", "sari",
         "Indonesian young woman age 24 bright warm gentle smiling voice feeling a sudden sweet spark of familiarity",
         "Boleh. Kebetulan selalu kubawa.",
         "\"Boleh.\nKebetulan selalu kubawa.\"", None),
        ("E03_06_SariVO", "sari_vo", "sari",
         "Indonesian young woman age 24 warm happy peaceful hopeful sunset monologue",
         "Nggak tahu kenapa, tapi rasanya aku baru aja ketemu rumah.",
         "Nggak tahu kenapa, rasanya\naku baru aja ketemu rumah.", None),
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


def norm_rms(wav: np.ndarray, db: float = -18.3, pk: float = 0.85) -> np.ndarray:
    out = wav * ((10.0**(db/20.0)) / float(np.sqrt(np.mean(wav**2) + 1e-12)))
    m = float(np.max(np.abs(out))) if out.size else 0.0
    if m > pk: out *= pk / m
    return out.astype(np.float32)


def phone_fx(wav: np.ndarray, sr: int = SR) -> np.ndarray:
    sos = signal.butter(4, [360.0, 3400.0], btype="bandpass", fs=sr, output="sos")
    y = signal.sosfiltfilt(sos, wav.astype(np.float64))
    bp, ap = signal.butter(2, [1200.0, 2200.0], btype="bandpass", fs=sr)
    y = np.tanh((y + 0.30*signal.filtfilt(bp, ap, y)) * 1.55) / 1.40
    hiss = signal.sosfilt(sos, np.random.default_rng(42).normal(0, 0.002, size=len(y)))
    return norm_rms((y + hiss).astype(np.float32), db=-19.6, pk=0.78)


def synth_all() -> dict:
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    all_items = [it for ep in ("E01", "E02", "E03") for it in EP_LINES[ep]]
    need = []
    for lid, spk, ak, instr, txt, sub, fx in all_items:
        h = hashlib.sha256(f"{MODEL_ID}|{ak}|{instr}|{txt}|{fx}".encode()).hexdigest()[:16]
        if not (CLIPS_DIR / f"{lid}.wav").is_file() or cache.get(lid) != h:
            need.append((lid, h))

    model = None
    anchors = {}
    if need:
        sr_np, _ = sf.read(str(SARI_ANCHOR), dtype="float32")
        bm_np, _ = sf.read(str(BIMA_ANCHOR), dtype="float32")
        if sr_np.ndim > 1: sr_np = sr_np.mean(axis=1)
        if bm_np.ndim > 1: bm_np = bm_np.mean(axis=1)
        anchors = {"sari": mx.array(sr_np), "bima": mx.array(bm_np)}
        t0 = time.perf_counter()
        print(f"[VoxCPM2 V5] Loading {MODEL_ID} for {len(need)} trilogy line(s)...")
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2 V5] Loaded in {time.perf_counter()-t0:.2f}s")

    out = {}; nm = dict(need)
    for lid, spk, ak, instr, txt, sub, fx in all_items:
        op = CLIPS_DIR / f"{lid}.wav"
        if lid in nm:
            ct0 = time.perf_counter()
            mtok = max(110, min(360, int(len(txt.split()) * 26 + 65)))
            ch = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, ref_audio=anchors[ak], instruct=instr, inference_timesteps=16, cfg_value=2.25, max_tokens=mtok)]
            w = trim_sil(np.concatenate(ch), SR)
            w = phone_fx(w, SR) if fx == "phone_memo" else norm_rms(w, db=-18.3)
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


def s_click(f=2200.0):
    t = np.arange(int(SR*0.08), dtype=np.float64)/SR
    return ((0.6*np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*f*1.7*t))*np.exp(-t*60)*0.52).astype(np.float32)

def s_gallon_fill(dur=1.45):
    """Natural 19L Aqua-style gallon fill: rising hollow resonance pitch as water fills!"""
    n = int(SR*dur); t = np.arange(n, dtype=np.float64)/SR
    sos = signal.butter(3, [420, 3600], btype="bandpass", fs=SR, output="sos")
    noise = signal.sosfilt(sos, np.random.default_rng(19).normal(0, 1, size=n))
    f_res = 260.0 + 460.0 * (t/dur)**1.3
    glug = np.sin(2*np.pi*np.cumsum(f_res)/SR) * (0.5 + 0.5*np.sin(2*np.pi*13*t))
    env = np.sin(np.pi*np.clip(t/dur, 0, 1))**0.6
    return ((noise*0.24 + glug*0.18)*env).astype(np.float32)

def s_tick(hi=True):
    t = np.arange(int(SR*0.03), dtype=np.float64)/SR
    return (np.sin(2*np.pi*(3400 if hi else 2750)*t)*np.exp(-t*140)*0.22).astype(np.float32)

def s_pen_drop():
    y = np.zeros(int(SR*0.62), dtype=np.float32)
    for off, amp, fp, fw in [(0, 1.0, 1650, 520), (0.14, 0.5, 1890, 560), (0.25, 0.25, 2100, 600)]:
        i0 = int(off*SR); n = int(0.06*SR); t = np.arange(n, dtype=np.float64)/SR
        y[i0:i0+n] += ((0.55*np.sin(2*np.pi*fp*t)*np.exp(-t*90) + 0.45*np.sin(2*np.pi*fw*t)*np.exp(-t*60))*amp*0.48).astype(np.float32)
    return y

def s_sub(dur=1.2):
    t = np.arange(int(SR*dur), dtype=np.float64)/SR
    return (np.sin(2*np.pi*np.cumsum(64*np.exp(-t*0.8)+38)/SR)*np.minimum(t/0.02,1)*np.exp(-t*2.4)*0.42).astype(np.float32)

def s_bus_horn():
    t = np.arange(int(SR*0.75), dtype=np.float64)/SR
    env = np.minimum(t/0.05,1)*np.clip((0.75-t)/0.12,0,1)
    return ((0.55*np.sin(2*np.pi*310*t) + 0.45*np.sin(2*np.pi*392*t))*env*0.22).astype(np.float32)

def s_coastal_bed(total_s: float, warm_end: float, cello_start: float, happy_end: bool = False) -> np.ndarray:
    n = int(round(total_s*SR)); t = np.arange(n, dtype=np.float64)/SR
    out = np.zeros((n, 2), dtype=np.float64)
    # Gentle coastal ocean surf + breeze
    rng = np.random.default_rng(77)
    surf = signal.sosfilt(signal.butter(2, [90, 680], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, size=n))
    swell = 0.65 + 0.35*np.sin(2*np.pi*0.14*t)
    out[:, 0] += surf * swell * 0.028; out[:, 1] += surf * swell * 0.028

    # Warm nylon guitar arpeggio (0..warm_end, or in happy sunset finale of E03!)
    chords = [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 392.0]]
    cur = 0.05; idx = 0
    end_g = total_s - 0.15 if happy_end else warm_end
    while cur < end_g:
        ch = chords[(idx//8)%4]; nf = ch[idx%4]
        i0 = int(cur*SR); nn = min(int(1.2*SR), n-i0)
        if nn > 100:
            tt = np.arange(nn, dtype=np.float64)/SR
            pl = (0.7*np.sin(2*np.pi*nf*tt) + 0.25*np.sin(4*np.pi*nf*tt)*np.exp(-tt*4))*np.minimum(tt/0.01,1)*np.exp(-tt*3.2)*0.075
            out[i0:i0+nn, 0] += pl; out[i0:i0+nn, 1] += pl
        cur += 0.36; idx += 1

    if not happy_end and warm_end < total_s:
        ci = int(warm_end*SR); tn = int(0.15*SR)
        if ci + tn < n:
            out[ci:ci+tn, :] *= np.linspace(1, 0, tn)[:, None]
            out[ci+tn:, :] = surf[ci+tn:, None] * 0.022
        c0 = int(cello_start*SR)
        if c0 < n:
            tc = t[c0:] - cello_start
            vib = 1 + 0.004*np.sin(2*np.pi*4.8*tc)
            cel = (0.55*np.sin(2*np.pi*np.cumsum(110*vib)/SR) + 0.28*np.sin(2*np.pi*np.cumsum(164.8*vib)/SR) + 0.15*np.sin(2*np.pi*np.cumsum(261.6*vib)/SR))
            cel = signal.sosfilt(signal.butter(2, 850, btype="lowpass", fs=SR, output="sos"), cel)
            env = np.minimum(tc/0.8, 1)*np.clip((total_s-t[c0:])/0.1, 0, 1)*(0.055 + 0.08*np.clip(tc/max(1, total_s-cello_start), 0, 1)**1.5)
            out[c0:, 0] += cel*env; out[c0:, 1] += cel*env*1.04
    return out.astype(np.float32)


def finish_episode(ep: str, events: list, lines: dict, total_s: float, sfx_list: list, warm_end: float, cello_start: float, beats: dict, happy_end: bool = False):
    n = int(round(total_s*SR))
    dlg = np.zeros((n, 2), dtype=np.float32); sfx = np.zeros((n, 2), dtype=np.float32)
    for ev in events: place(dlg, lines[ev["id"]]["wav"], ev["start"], 1.0, ev["pan"])
    for snd, ts, g, pan in sfx_list: place(sfx, snd, ts, g, pan)
    bed = s_coastal_bed(total_s, warm_end, cello_start, happy_end=happy_end)

    env = np.abs(dlg[:, 0]) + np.abs(dlg[:, 1])
    k = np.ones(int(SR*0.14), dtype=np.float32)/int(SR*0.14)
    duck = np.convolve(np.where(np.convolve(env, k, mode="same") > 0.015, 0.56, 1.0).astype(np.float32), k, mode="same")
    pre = dlg*1.06 + sfx*0.88 + (bed*duck[:, None])*0.92
    pk = float(np.max(np.abs(pre)))
    if pk > 0.92: pre *= 0.90/pk

    tmp = AUDIO_DIR / f"{ep}_pre.wav"; master = AUDIO_DIR / f"{ep}_master.wav"
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ff = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ff, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{"):r1.stderr.rfind("}")+1])
    ln = f"loudnorm=I=-15:TP=-1.0:LRA=9:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
    subprocess.run([ff, "-y", "-i", str(tmp), "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master)], capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)

    tf = int(round(total_s*FPS))
    sm_a = np.zeros(n, dtype=np.float32); bm_a = np.zeros(n, dtype=np.float32); pm_a = np.zeros(n, dtype=np.float32)
    for ev in events:
        w = lines[ev["id"]]["wav"]; i0, i1 = int(round(ev["start"]*SR)), min(n, int(round(ev["start"]*SR))+len(w))
        if i1 <= i0: continue
        if ev["speaker"] == "sari": sm_a[i0:i1] += np.abs(w[:i1-i0])
        elif ev["speaker"] == "bima": bm_a[i0:i1] += np.abs(w[:i1-i0])
        elif ev["speaker"] == "bima_memo": pm_a[i0:i1] += np.abs(w[:i1-i0])
    rows = ["frame,time,sari_mouth,bima_mouth,phone_wave"]; spf = SR/float(FPS); sp = bp = pp = 0.0
    for fr in range(tf):
        s0, s1 = int(fr*spf), min(n, int((fr+1)*spf))
        s = min(1, float(np.mean(sm_a[s0:s1])*7.2)) if s1 > s0 else 0
        b = min(1, float(np.mean(bm_a[s0:s1])*7.2)) if s1 > s0 else 0
        p = min(1, float(np.mean(pm_a[s0:s1])*8.5)) if s1 > s0 else 0
        sp, bp, pp = 0.55*s+0.45*sp, 0.55*b+0.45*bp, 0.60*p+0.40*pp
        rows.append(f"{fr},{fr/FPS:.4f},{sp:.3f},{bp:.3f},{pp:.3f}")
    (AUDIO_DIR / f"lipsync_{ep}.csv").write_text("\n".join(rows) + "\n")
    tl = {"episode": ep, "fps": FPS, "total_duration": total_s, "total_frames": tf, "beats": beats, "lines": events}
    (AUDIO_DIR / f"timeline_{ep}.json").write_text(json.dumps(tl, indent=2, ensure_ascii=False) + "\n")
    print(f"[MASTER {ep}] Saved {master.name} ({total_s:.2f}s, {tf} frames)")


def main():
    lines = synth_all()

    # --- EPISODE 01 ---
    cur = 0.25; ev1 = []
    def a1(lid, gap, pan=0.0):
        nonlocal cur; cur += gap; it = lines[lid]; s, e = round(cur, 3), round(cur+it["duration"], 3); cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "pan": pan, "sub": it["sub"]}; ev1.append(ev); return ev
    _ = a1("E01_01a_SariVO", 0.0); e1b = a1("E01_01b_SariVO", 0.24); b1e = round(e1b["end"]+0.22, 3)
    cur = b1e; _ = a1("E01_02a_SariVO", 0.12); e2b = a1("E01_02b_Bima", 0.22, 0.14); b2e = round(e2b["end"]+0.22, 3)
    c1 = round(b2e+0.25, 3); c2 = round(c1+0.18, 3); gf = round(c2+0.08, 3); bench = round(gf+1.35, 3)
    cur = bench; e3 = a1("E01_03_SariVO", 0.12); b3e = round(e3["end"]+0.32, 3)
    cur = b3e; _ = a1("E01_04a_Bima", 0.45, 0.16); e4b = a1("E01_04b_Sari", 0.24, -0.16); b4e = round(e4b["end"]+0.22, 3)
    ptap = round(b4e+0.24, 3); cur = round(ptap+0.18, 3)
    _ = a1("E01_05a_Memo1", 0.0, 0.20); e5b = a1("E01_05b_Memo2", 0.40, 0.20); e5c = a1("E01_05c_Bima", 0.45, 0.16); b5e = round(e5c["end"]+0.22, 3)
    pdrop = round(b5e+0.12, 3); cur = round(b5e+0.42, 3); e6 = a1("E01_06_Sari", 0.0, -0.06); rehook1 = round(e6["end"]+0.22, 3); tot1 = round(rehook1+2.65, 3)
    sfx1 = [(s_click(2150), c1, 0.9, 0.05), (s_click(2420), c2, 0.95, 0.05), (s_gallon_fill(1.30), gf, 0.88, 0.0),
            (s_tick(True), ptap, 0.8, 0.22), (s_sub(), e5b["start"]+0.4, 0.88, 0.0), (s_pen_drop(), pdrop, 0.9, -0.08)]
    tt = bench + 0.15; ti = 0
    while tt < b3e - 0.12: sfx1.append((s_tick(ti%2==0), tt, 0.45, -0.1)); tt += 0.42; ti += 1
    finish_episode("E01", ev1, lines, tot1, sfx1, b3e, b5e, {
        "b01_end": b1e, "b02_end": b2e, "c1": c1, "c2": c2, "gf": gf, "bench": bench, "b03_end": b3e,
        "b04_end": b4e, "ptap": ptap, "b05_end": b5e, "pdrop": pdrop, "rehook": rehook1, "end": tot1
    })

    # --- EPISODE 02 ---
    cur = 0.25; ev2 = []
    def a2(lid, gap, pan=0.0):
        nonlocal cur; cur += gap; it = lines[lid]; s, e = round(cur, 3), round(cur+it["duration"], 3); cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "pan": pan, "sub": it["sub"]}; ev2.append(ev); return ev
    e21 = a2("E02_01_SariVO", 0.0); b21e = round(e21["end"]+0.24, 3)
    cur = b21e; e22 = a2("E02_02_SariVO", 0.16); b22e = round(e22["end"]+0.26, 3)
    cur = b22e; e23 = a2("E02_03_BimaMemo", 0.22, 0.08); b23e = round(e23["end"]+0.28, 3)
    horn_t = round(b23e+0.12, 3); cur = round(b23e+0.55, 3)
    _ = a2("E02_04a_Sari", 0.0, -0.14); e24b = a2("E02_04b_Bima", 0.30, 0.16); b24e = round(e24b["end"]+0.35, 3)
    b25e = round(b24e+1.65, 3) # Peredaan notebook sketch reveal!
    cur = b25e; e26 = a2("E02_06_SariVO", 0.12); tot2 = round(e26["end"]+2.25, 3)
    sfx2 = [(s_sub(), 0.25, 0.72, 0), (s_bus_horn(), horn_t, 0.80, 0.25), (s_sub(), b25e, 0.82, 0)]
    finish_episode("E02", ev2, lines, tot2, sfx2, b21e, b22e, {
        "b01_end": b21e, "b02_end": b22e, "b03_end": b23e, "horn": horn_t, "b04_end": b24e, "b05_end": b25e, "end": tot2
    })

    # --- EPISODE 03 (FINAL) ---
    cur = 0.25; ev3 = []
    def a3(lid, gap, pan=0.0):
        nonlocal cur; cur += gap; it = lines[lid]; s, e = round(cur, 3), round(cur+it["duration"], 3); cur = e
        ev = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "pan": pan, "sub": it["sub"]}; ev3.append(ev); return ev
    e31 = a3("E03_01_SariVO", 0.0); b31e = round(e31["end"]+0.22, 3)
    cur = b31e; e32 = a3("E03_02_Sari", 0.16); b32e = round(e32["end"]+0.24, 3)
    c31 = round(b32e+0.25, 3); c32 = round(c31+0.18, 3); gf3 = round(c32+0.08, 3); bus_cut = round(gf3+1.45, 3)
    cur = bus_cut; _ = a3("E03_04a_Bima", 0.45, 0.16); e34b = a3("E03_04b_Sari", 0.30, -0.16); b34e = round(e34b["end"]+0.45, 3)
    cur = b34e + 0.85; e36 = a3("E03_06_SariVO", 0.0); sw_on = round(e36["end"]+0.25, 3); tot3 = round(sw_on+2.50, 3)
    sfx3 = [(s_bus_horn(), 0.20, 0.65, 0.3), (s_click(2150), c31, 0.9, -0.05), (s_click(2420), c32, 0.95, -0.05),
            (s_gallon_fill(1.30), gf3, 0.88, 0.0), (s_tick(True), sw_on, 0.85, -0.1), (s_tick(False), sw_on+1.0, 0.85, -0.1)]
    finish_episode("E03", ev3, lines, tot3, sfx3, tot3, tot3, {
        "b01_end": b31e, "b02_end": b32e, "c1": c31, "c2": c32, "gf": gf3, "bus_cut": bus_cut,
        "b04_end": b34e, "sw_on": sw_on, "end": tot3
    }, happy_end=True)

if __name__ == "__main__":
    main()
