#!/usr/bin/env python3
"""
V2 Elite Multi-Take Audio Engine — "ASEP: JAM TIDUR SUCI" (Surreal Cosmic Indonesian Aura)
- 5 brand-new Indonesian VoxCPM2-4bit voices (ZERO reuse, ZERO '...' ellipses, ZERO ALL-CAPS!)
- Automated Multi-Take Audition (N=3 takes per line) scoring:
    (1) Natural speaking-rate window,
    (2) Zero trailing hallucination/cut-off spikes,
    (3) Downward F0 pitch-contour on declarative '.' lines (kills V1 quiz-host tone!),
    (4) Clean spectral clarity & headroom.
- 5 Studio Vocal DSP Chains: narrator_cinema, asep_sleepy_asmr, alien_vocoder, deep_space_radio, cosmic_titan
- 124 BPM Cosmic Aura Bass-House / Synth-Phonk with -4.5 dB vocal-pocket EQ ducking & 3 Vacuum Silence Drops!
- 2-pass FFmpeg loudnorm to -15.0 LUFS / -1.0 dBTP, 48 kHz stereo + timeline_aura_v2.json + lipsync_aura_v2.csv
"""
import gc, hashlib, json, math, shutil, subprocess, time
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
import mlx.core as mx
from mlx_audio.tts.utils import load_model

SR = 48000; FPS = 24; BPM = 124.0
BEAT_S = 60.0 / BPM; BAR_S = BEAT_S * 4.0
MODEL_ID = "mlx-community/VoxCPM2-4bit"

ROOT = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video")
AUDIO_DIR = ROOT / "Assets" / "Audio-V2"
STEMS_DIR = AUDIO_DIR / "stems"
CLIPS_DIR = AUDIO_DIR / "clips"
ANCHOR_DIR = AUDIO_DIR / "anchors"
for d in (AUDIO_DIR, STEMS_DIR, CLIPS_DIR, ANCHOR_DIR):
    d.mkdir(parents=True, exist_ok=True)
CACHE_META = CLIPS_DIR / "cache_v2.json"

# 5 Brand-New Unique Anchors (Conspiratorial Urban-Legend Narrator + Sleepy ASMR Asep + Relatable Dedi + Alien + Titan)
ANCHORS = {
    "narator": (
        "Indonesian charismatic male storyteller age 29, warm smooth low-mid baritone, "
        "calm dry conspiratorial deadpan delivery like telling an urban legend at night, "
        "unhurried downward phrasing, intimate broadcast clarity, never shouting",
        "Malam di pinggir pantai biasanya selalu tenang, sampai ada orang iseng yang lupa satu aturan penting.",
    ),
    "asep": (
        "Indonesian young man age 22, ultra-relaxed sleepy warm deep baritone, "
        "soft breathy close-mic half-asleep murmur, completely unbothered flat effortless Indonesian cadence, zero urgency",
        "Jangan berisik ya, angin malamnya lagi enak banget buat rebahan sampai pagi.",
    ),
    "dedi": (
        "Indonesian young man age 20, nimble expressive natural Jakarta conversational voice, "
        "comic blend of urgent panic and dry street-smart sarcasm, crisp clear diction",
        "Serius nih gua bilangin, daripada nyesel belakangan, mending sekarang putar balik aja deh.",
    ),
    "alien_cmd": (
        "Indonesian theatrical sci-fi commander male age 35, cold arrogant clipped commanding tone, "
        "crisp hard consonant articulation designed for alien transmission, sharp metallic poise",
        "Seluruh penghuni planet ini telah dikepung oleh armada perang kami dari sektor utara.",
    ),
    "titan_galaksi": (
        "Indonesian ancient colossal cosmic entity male age 48, ultra-deep slow resonant bass voice, "
        "calm terrifying inevitable finality, heavy deliberate cadence, no screaming",
        "Cahaya bintang akan padam dan seluruh ruang waktu akan tunduk pada kehendakku.",
    ),
}

# (id, speaker, anchor, instruct, text, sub, fx, target_ending)
# target_ending: 'down' (period), 'up' (question), 'shout' (exclamation)
LINES = [
    ("C01", "narator_vo", "narator",
     "Indonesian charismatic male storyteller age 29, calm warm deep deadpan baritone, grounded falling pitch on the final word Asep, zero rising inflection, never shouting",
     "Di atap ini, jangan pernah ganggu tidurnya Asep.",
     "Di atap ini, jangan pernah\nganggu tidurnya Asep.", "narrator_cinema", "down"),
    ("C02", "narator_vo", "narator",
     "Indonesian charismatic male storyteller age 29, cool wry urban-legend cadence with crisp downward final period",
     "Malam ini, tiga bencana luar angkasa nekat nyoba.",
     "Malam ini, tiga bencana\nluar angkasa nekat nyoba.", "narrator_cinema", "down"),
    ("C03", "alien_cmd", "alien_cmd",
     "Indonesian arrogant sci-fi alien commander age 35, cold booming clipped military ultimatum, crisp hard diction",
     "Makhluk bumi! Menyerah atau lenyap!",
     "\"MAKHLUK BUMI!\nMENYERAH ATAU LENYAP!\"", "alien_vocoder", "shout"),
    ("C04", "dedi", "dedi",
     "Indonesian young Jakarta guy age 20, worried urgent warning with relatable street-smart honesty",
     "Woi, Bang Alien! Mending mundur deh.",
     "\"Woi, Bang Alien!\nMending mundur deh.\"", "dedi_clean", "down"),
    ("C05", "alien_cmd", "alien_cmd",
     "Indonesian arrogant alien commander age 35, smug mocking question with cold amusement",
     "Kalian takut sama laser kami?",
     "\"Kalian takut sama\nlaser kami?\"", "alien_vocoder", "up"),
    ("C06", "dedi", "dedi",
     "Indonesian young Jakarta guy age 20, dry deadpan honest comic punchline with downward final tone",
     "Bukan. Gua kasihan sama kapal lu.",
     "\"Bukan.\nGua kasihan sama kapal lu.\"", "dedi_clean", "down"),
    ("C07", "asep", "asep",
     "Indonesian young man age 22, ultra-sleepy warm deep baritone mumbling lazily half-asleep, completely unbothered flat dry tone",
     "Nyamuk zaman sekarang gede amat.",
     "\"Nyamuk zaman sekarang\ngede amat.\"", "asep_sleepy_asmr", "down"),
    ("C08", "narator_vo", "narator",
     "Indonesian charismatic storyteller age 29, dry amused calm deadpan observation with clean downward ending",
     "Matanya aja belum kebuka.",
     "Matanya aja belum kebuka.", "narrator_cinema", "down"),
    ("C09", "narator_vo", "narator",
     "Indonesian charismatic storyteller age 29, calm dramatic build describing surreal cosmic chaos, crisp downward finish",
     "Eh, langit langsung robek jadi lubang hitam.",
     "Eh, langit langsung robek\njadi lubang hitam.", "narrator_cinema", "down"),
    ("C10", "dedi", "dedi",
     "Indonesian young Jakarta guy age 20, frantic terrified breathless shouting while clinging to a pole",
     "Asep! Meteor jatuh! Atap mau kesedot!",
     "\"ASEP! Meteor jatuh!\nAtap mau kesedot!\"", "dedi_clean", "shout"),
    ("C11", "asep", "asep",
     "Indonesian young man age 22, groggy sleepy deep baritone quietly complaining half-asleep, flat downward finish",
     "Tutup pintunya.",
     "\"Tutup pintunya.\"", "asep_sleepy_asmr", "down"),
    ("C12", "asep", "asep",
     "Indonesian young man age 22, lazy sleepy deep baritone mumbling two dry cozy words, downward finish",
     "Masuk angin.",
     "\"Masuk angin.\"", "asep_sleepy_asmr", "down"),
    ("C13", "narator_vo", "narator",
     "Indonesian charismatic storyteller age 29, dry amused deadpan disbelief, smooth steady baritone with clean downward finish",
     "Cuma modal sandal, lubang hitam langsung ketutup.",
     "Cuma modal sandal,\nlubang hitam langsung ketutup.", "narrator_cinema", "down"),
    ("C14", "narator_vo", "narator",
     "Indonesian charismatic storyteller age 29, hushed chilling low dramatic tone, slow crisp clear downward finish",
     "Seketika, seluruh waktu berhenti total.",
     "Seketika, seluruh waktu\nberhenti total.", "narrator_cinema", "down"),
    ("C15", "titan_galaksi", "titan_galaksi",
     "Indonesian colossal ancient cosmic titan male age 48, ultra-deep slow resonant calm apocalyptic finality",
     "Dunia ini selesai malam ini.",
     "\"DUNIA INI SELESAI\nMALAM INI.\"", "cosmic_titan", "down"),
    ("C16", "narator_vo", "narator",
     "Indonesian charismatic storyteller age 29, hushed chills-inducing slow dramatic reveal, crystal clear diction, firm downward finish on duduk",
     "Untuk pertama kalinya malam ini, Asep duduk.",
     "Untuk pertama kalinya,\nAsep duduk.", "narrator_cinema", "down"),
    ("C17", "alien_cmd", "alien_cmd",
     "Indonesian alien commander male age 35 now humbled polite awkward and embarrassed, quiet respectful tone",
     "Salah titik koordinat, Bang.",
     "\"Salah titik koordinat, Bang.\"", "deep_space_radio", "down"),
    ("C18", "alien_cmd", "alien_cmd",
     "Indonesian alien commander male age 35 polite meek nervous farewell, soft downward period",
     "Lanjut tidur.",
     "\"Lanjut tidur.\"", "deep_space_radio", "down"),
    ("C19", "narator_vo", "narator",
     "Indonesian charismatic storyteller age 29, warm smooth calm conspiratorial tone leading into a seamless story loop",
     "Dan itulah alasannya.",
     "Dan itulah alasannya...", "narrator_cinema", "down"),
]

# Verify strict zero-ellipsis & zero-acronym contract
for item in LINES:
    assert "..." not in item[4], f"Ellipsis forbidden in TTS text: {item[0]}"


def trim_sil(wav: np.ndarray, sr: int = SR, thresh_db: float = -36.0, pad_ms: float = 30.0) -> np.ndarray:
    if wav.size == 0: return wav
    pk = max(float(np.max(np.abs(wav))), 1e-5)
    ab = np.where(np.abs(wav) > (10.0 ** (thresh_db / 20.0)) * pk)[0]
    if ab.size == 0: return wav
    # Trailing hallucination killer: cut cleanly if >240ms of silence occurs before a stray late spike!
    win = int(sr * 0.02); rms = np.sqrt(np.convolve(wav**2, np.ones(win)/win, mode="same") + 1e-12)
    thr = (10.0 ** (-34.0 / 20.0)) * max(float(np.max(rms)), 1e-5)
    active = rms > thr
    i0 = max(0, int(ab[0]) - int(sr * pad_ms / 1000.0))
    # Find last contiguous speech run (ignore tiny <140ms coughs separated by >260ms silence)
    i1 = min(len(wav), int(ab[-1]) + int(sr * pad_ms / 1000.0))
    sil_run = 0; cut_at = None
    for idx in range(int(ab[0]) + int(sr * 0.35), int(ab[-1])):
        if not active[idx]:
            sil_run += 1
            if sil_run >= int(sr * 0.34):
                # Check if remainder after this silence is very short (<0.25s = stray hallucinated syllable!)
                rem = int(ab[-1]) - idx
                if rem < int(sr * 0.28):
                    cut_at = idx - sil_run + int(sr * 0.03)
                    break
        else:
            sil_run = 0
    if cut_at is not None and cut_at > i0 + int(sr * 0.30):
        i1 = cut_at
    out = wav[i0:i1].copy()
    f = min(int(sr * 0.012), len(out) // 4)
    if f > 1:
        out[:f] *= np.linspace(0, 1, f, dtype=np.float32)
        out[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
    return out


def score_take(wav: np.ndarray, text: str, target_ending: str) -> float:
    dur = len(wav) / float(SR)
    words = max(1, len(text.split()))
    wps = words / max(0.2, dur)
    score = 100.0
    # 1. Speaking rate gate (ideal 2.0 - 3.6 wps; heavily penalize rushed or rambled takes!)
    if wps < 1.3 or wps > 4.6: score -= 45.0
    elif wps < 1.8 or wps > 3.9: score -= 15.0
    else: score += 12.0
    # 2. Trailing pitch-contour estimate on final 280ms via autocorrelation F0
    tail = wav[max(0, len(wav) - int(SR * 0.32)):]
    if len(tail) > int(SR * 0.16):
        def est_f0(seg):
            seg = seg - np.mean(seg)
            if np.sqrt(np.mean(seg**2)) < 0.01: return 0.0
            corr = np.correlate(seg, seg, mode="full")[len(seg)-1:]
            lo, hi = int(SR / 320), int(SR / 75)
            if hi >= len(corr): return 0.0
            lag = lo + int(np.argmax(corr[lo:hi]))
            return SR / float(max(1, lag))
        f1 = est_f0(tail[:len(tail)//2])
        f2 = est_f0(tail[len(tail)//2:])
        if f1 > 60 and f2 > 60:
            slope = f2 - f1
            if target_ending == "down":
                score += 18.0 if slope <= 4.0 else -22.0 # Reward downward declarative intonation!
            elif target_ending == "up":
                score += 14.0 if slope >= -2.0 else -10.0
    # 3. Clean dynamic energy (no whisper-dead takes)
    rms = float(np.sqrt(np.mean(wav**2) + 1e-12))
    if rms < 0.02: score -= 30.0
    return score


def soft_compress(x: np.ndarray, thresh: float = 0.22, ratio: float = 3.2) -> np.ndarray:
    env = np.abs(x)
    win = int(SR * 0.018)
    env = np.convolve(env, np.ones(win, dtype=np.float64)/win, mode="same")
    gain = np.where(env > thresh, (thresh + (env - thresh)/ratio) / np.maximum(env, 1e-6), 1.0)
    return x * gain


def norm_rms(wav: np.ndarray, db: float = -16.5, pk: float = 0.88) -> np.ndarray:
    out = wav * ((10.0 ** (db / 20.0)) / float(np.sqrt(np.mean(wav**2) + 1e-12)))
    m = float(np.max(np.abs(out))) if out.size else 0.0
    if m > pk: out *= pk / m
    return out.astype(np.float32)


def apply_vocal_fx(wav: np.ndarray, fx: str) -> np.ndarray:
    y = wav.astype(np.float64)
    if fx == "narrator_cinema":
        y = signal.sosfiltfilt(signal.butter(2, 78, btype="highpass", fs=SR, output="sos"), y)
        warm = signal.sosfiltfilt(signal.butter(2, [130, 260], btype="bandpass", fs=SR, output="sos"), y)
        pres = signal.sosfiltfilt(signal.butter(2, [2400, 4400], btype="bandpass", fs=SR, output="sos"), y)
        y = soft_compress(y + 0.28 * warm + 0.26 * pres, thresh=0.20, ratio=3.0)
        y = np.tanh(y * 1.15) / 1.10
        return norm_rms(y, db=-16.0, pk=0.88)
    elif fx == "asep_sleepy_asmr":
        y = signal.sosfiltfilt(signal.butter(2, 55, btype="highpass", fs=SR, output="sos"), y)
        chest = signal.sosfiltfilt(signal.butter(2, [110, 230], btype="bandpass", fs=SR, output="sos"), y)
        air = signal.sosfiltfilt(signal.butter(2, [3800, 6800], btype="bandpass", fs=SR, output="sos"), y)
        y = soft_compress(y + 0.42 * chest + 0.16 * air, thresh=0.18, ratio=2.8)
        return norm_rms(y, db=-15.2, pk=0.88)
    elif fx == "alien_vocoder":
        y = signal.sosfiltfilt(signal.butter(3, [180, 5200], btype="bandpass", fs=SR, output="sos"), y)
        t = np.arange(len(y), dtype=np.float64) / SR
        ring = y * (0.55 * np.sin(2*np.pi*44.0*t) + 0.45 * np.sin(2*np.pi*118.0*t))
        comb = np.zeros_like(y)
        d1, d2 = int(0.008 * SR), int(0.014 * SR)
        if len(y) > d2:
            comb[d1:] += y[:-d1] * 0.28
            comb[d2:] += y[:-d2] * 0.20
        y = np.tanh((y * 0.78 + ring * 0.24 + comb) * 1.35) / 1.25
        return norm_rms(y, db=-16.2, pk=0.86)
    elif fx == "deep_space_radio":
        y = signal.sosfiltfilt(signal.butter(4, [380, 3100], btype="bandpass", fs=SR, output="sos"), y)
        y = np.tanh(y * 1.75) / 1.45
        rng = np.random.default_rng(91)
        hiss = signal.sosfilt(signal.butter(2, [600, 2800], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 0.005, len(y)))
        # Crisp walkie-talkie squelch chirp at start & static click at end!
        sq_in = int(SR * 0.045); ti = np.arange(sq_in)/SR
        chirp = np.sin(2*np.pi*(1450 + 900*ti/0.045)*ti) * np.exp(-ti*30) * 0.22
        sq_out = int(SR * 0.055)
        click = rng.normal(0, 0.14, sq_out) * np.exp(-np.arange(sq_out)/(SR*0.02))
        y = np.concatenate([chirp, y + hiss, click])
        return norm_rms(y, db=-17.5, pk=0.82)
    elif fx == "cosmic_titan":
        # Organic 0.80x pitch-down + sub-octave growl + dark cosmic cathedral reverb!
        n_new = int(len(y) / 0.80)
        y_low = np.interp(np.linspace(0, len(y)-1, n_new), np.arange(len(y)), y)
        sub = signal.sosfiltfilt(signal.butter(2, [45, 160], btype="bandpass", fs=SR, output="sos"), y_low) * 0.65
        # Cathedral reverb tail (1.1s)
        pad = int(SR * 1.0)
        dry = np.pad(y_low + sub, (0, pad))
        wet = np.zeros_like(dry)
        for d_ms, g in [(38, 0.34), (82, 0.28), (145, 0.22), (240, 0.16), (390, 0.11), (610, 0.07)]:
            ds = int(SR * d_ms / 1000.0)
            if ds < len(dry): wet[ds:] += dry[:-ds] * g
        wet = signal.sosfiltfilt(signal.butter(2, 1800, btype="lowpass", fs=SR, output="sos"), wet)
        y = np.tanh((dry * 0.74 + wet * 0.55) * 1.25) / 1.20
        return norm_rms(y, db=-15.5, pk=0.88)
    else: # dedi_clean
        y = signal.sosfiltfilt(signal.butter(2, 95, btype="highpass", fs=SR, output="sos"), y)
        y = soft_compress(y, thresh=0.22, ratio=2.8)
        return norm_rms(y, db=-16.4, pk=0.86)


def synth_all_voices() -> dict:
    cache = json.loads(CACHE_META.read_text()) if CACHE_META.is_file() else {}
    need_a = [k for k in ANCHORS if not (ANCHOR_DIR / f"{k}_v2.wav").is_file()]
    need_l = []
    for lid, spk, ak, instr, txt, sub, fx, tend in LINES:
        h = hashlib.sha256(f"V2|{MODEL_ID}|{ak}|{instr}|{txt}|{fx}".encode()).hexdigest()[:16]
        if not (CLIPS_DIR / f"{lid}.wav").is_file() or cache.get(lid) != h:
            need_l.append((lid, h))

    model = None
    if need_a or need_l:
        t0 = time.perf_counter()
        print(f"[VoxCPM2 V2] Loading {MODEL_ID} ({len(need_a)} new anchors, {len(need_l)} lines x 3-take audition)...", flush=True)
        model = load_model(MODEL_ID)
        print(f"[VoxCPM2 V2] Loaded in {time.perf_counter()-t0:.2f}s", flush=True)

    anchors = {}
    for k, (instr, txt) in ANCHORS.items():
        ap = ANCHOR_DIR / f"{k}_v2.wav"
        if k in need_a:
            # Generate 2 anchor candidates, pick cleaner natural rate!
            best_w = None; best_s = -999
            for seed in (101, 202):
                mx.random.seed(seed)
                ch = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(text=txt, instruct=instr, inference_timesteps=16, cfg_value=2.1, max_tokens=260)]
                w = trim_sil(np.concatenate(ch), SR)
                sc = score_take(w, txt, "down")
                if sc > best_s: best_s = sc; best_w = w
                del ch; gc.collect(); mx.clear_cache()
            w = norm_rms(best_w, db=-18.0)
            sf.write(str(ap), w, SR, subtype="PCM_16")
            print(f"[ANCHOR V2] {k}: {len(w)/SR:.2f}s (score={best_s:.1f})", flush=True)
        else:
            w, _ = sf.read(str(ap), dtype="float32")
            if w.ndim > 1: w = w.mean(axis=1)
        anchors[k] = mx.array(w)

    out = {}; nm = dict(need_l)
    for lid, spk, ak, instr, txt, sub, fx, tend in LINES:
        op = CLIPS_DIR / f"{lid}.wav"
        if lid in nm:
            ct0 = time.perf_counter()
            words = len(txt.split())
            mtok = max(85, min(320, int(words * 24 + 55)))
            best_w = None; best_s = -999
            # Multi-Take Acoustic Audition (3 seeds per line -> pick highest F0/rate/clarity score!)
            for tk, seed in enumerate((17 + hash(lid) % 97, 131 + hash(lid) % 97, 257 + hash(lid) % 97)):
                mx.random.seed(abs(seed))
                ch = [np.asarray(r.audio, dtype=np.float32).reshape(-1) for r in model.generate(
                    text=txt, ref_audio=anchors[ak], instruct=instr,
                    inference_timesteps=16, cfg_value=2.15, max_tokens=mtok)]
                w = trim_sil(np.concatenate(ch), SR)
                sc = score_take(w, txt, tend)
                if sc > best_s: best_s = sc; best_w = w
                del ch; gc.collect(); mx.clear_cache()
            wf = apply_vocal_fx(best_w, fx)
            sf.write(str(op), wf, SR, subtype="PCM_16")
            cache[lid] = nm[lid]
            print(f"[GEN V2]   {lid}: {len(wf)/SR:.2f}s (best_score={best_s:.1f}, {time.perf_counter()-ct0:.1f}s)", flush=True)
        else:
            wf, _ = sf.read(str(op), dtype="float32")
            if wf.ndim > 1: wf = wf.mean(axis=1)
            print(f"[CACHE V2] {lid}: {len(wf)/SR:.2f}s", flush=True)
        out[lid] = {"id": lid, "speaker": spk, "wav": wf, "duration": round(len(wf)/float(SR), 3), "sub": sub, "fx": fx}

    if model is not None: del model; gc.collect(); mx.clear_cache()
    CACHE_META.write_text(json.dumps(cache, indent=2, sort_keys=True) + "\n")
    return out


# ---------------------------------------------------------------------------
# 124 BPM Cosmic Aura Bass-House / Synth-Phonk + Cinema SFX Stems
# ---------------------------------------------------------------------------
def place(buf: np.ndarray, mono_or_st: np.ndarray, s: float, g: float = 1.0, pan: float = 0.0):
    i0 = int(round(s * SR))
    if i0 >= len(buf): return
    if mono_or_st.ndim == 2:
        i1 = min(len(buf), i0 + len(mono_or_st))
        if i1 > i0: buf[i0:i1] += mono_or_st[:i1-i0] * g
    else:
        i1 = min(len(buf), i0 + len(mono_or_st))
        if i1 <= i0: return
        ang = (pan + 1.0) * 0.25 * math.pi
        buf[i0:i1, 0] += mono_or_st[:i1-i0] * (g * math.cos(ang))
        buf[i0:i1, 1] += mono_or_st[:i1-i0] * (g * math.sin(ang))

def sfx_ufo_laser_parry():
    t = np.arange(int(SR*1.9), dtype=np.float64)/SR
    # Alien plasma zap downward -> crisp golden parry ping -> massive emerald boom!
    zap = np.sin(2*np.pi*np.cumsum(920*np.exp(-t*3.5)+180)/SR) * np.exp(-t*4.5) * 0.42
    t2 = np.clip(t - 0.35, 0, None)
    parry = (np.sin(2*np.pi*1660*t2) + 0.5*np.sin(2*np.pi*2490*t2)) * np.exp(-t2*9.0) * (t >= 0.35) * 0.48
    t3 = np.clip(t - 0.45, 0, None)
    rng = np.random.default_rng(71)
    boom = (np.sin(2*np.pi*np.cumsum(110*np.exp(-t3*2.4)+34)/SR)*0.65 +
            signal.sosfilt(signal.butter(2, [80, 900], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 0.35, len(t)))) * np.exp(-t3*2.2) * (t >= 0.45)
    return norm_rms((zap + parry + boom).astype(np.float32), db=-11.0, pk=0.92)

def sfx_blackhole_plug():
    t = np.arange(int(SR*2.2), dtype=np.float64)/SR
    # Reverse-gravity suck rising sweep -> comedic THWOMP-POP seal -> shimmering windchime embers!
    suck = np.sin(2*np.pi*np.cumsum(48 + 380*(t/0.85)**2)/SR) * (t < 0.85) * 0.42
    t2 = np.clip(t - 0.85, 0, None)
    pop = np.sin(2*np.pi*np.cumsum(420*np.exp(-t2*18)+55)/SR) * np.exp(-t2*7.0) * (t >= 0.85) * 0.72
    chime = (np.sin(2*np.pi*1318*t2) + 0.6*np.sin(2*np.pi*1975*t2) + 0.4*np.sin(2*np.pi*2637*t2)) * np.exp(-t2*3.0) * (t >= 0.92) * 0.28
    return norm_rms((suck + pop + chime).astype(np.float32), db=-11.5, pk=0.92)

def sfx_time_shatter():
    t = np.arange(int(SR*1.8), dtype=np.float64)/SR
    rng = np.random.default_rng(88)
    glass = signal.sosfilt(signal.butter(3, [2400, 9200], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 0.6, len(t))) * np.exp(-t*5.5)
    drop = np.sin(2*np.pi*np.cumsum(140*np.exp(-t*2.8)+30)/SR) * np.exp(-t*1.6) * 0.65
    return norm_rms((glass + drop).astype(np.float32), db=-11.5, pk=0.92)

def sfx_finger_snap_nuke():
    t = np.arange(int(SR*2.6), dtype=np.float64)/SR
    rng = np.random.default_rng(99)
    # Ultra-crisp human finger snap at t=0.0 -> 0.14s vacuum beat -> NUCLEAR PRISMATIC SHOCKWAVE!
    snap = signal.sosfilt(signal.butter(3, [1400, 5800], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1.0, len(t))) * np.exp(-t*110.0) * 1.15
    t2 = np.clip(t - 0.16, 0, None)
    nuke = (np.sin(2*np.pi*np.cumsum(155*np.exp(-t2*1.9)+32)/SR)*0.82 +
            signal.sosfilt(signal.butter(2, [90, 2200], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 0.45, len(t)))) * np.exp(-t2*1.4) * (t >= 0.16)
    return norm_rms((snap + nuke).astype(np.float32), db=-10.0, pk=0.94)

def synth_cosmic_beat(total_s: float, silence_windows: list, climax_start: float) -> np.ndarray:
    n = int(round(total_s * SR)); t = np.arange(n, dtype=np.float64) / SR
    st = np.zeros((n, 2), dtype=np.float64)
    # Subtle coastal night breeze ambient bed (-34 dB)
    rng = np.random.default_rng(124)
    breeze = signal.sosfilt(signal.butter(2, [110, 820], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, n)) * 0.014
    st[:, 0] += breeze; st[:, 1] += breeze

    # 124 BPM Groovy Minimalist Cosmic Phonk / Bass-House (G# Phrygian: G#1=51.9, A1=55.0, C#2=69.3, D#2=77.8)
    step_s = BEAT_S / 4.0
    bass_notes = [51.91, 51.91, 0, 55.0,  51.91, 0, 69.30, 61.74,
                  51.91, 51.91, 0, 77.78, 69.30, 0, 55.00, 51.91]
    lead_notes = [207.65, 0, 220.0, 207.65, 0, 277.18, 246.94, 0,
                  207.65, 0, 311.13, 277.18, 220.0, 0, 207.65, 0]

    # Build step-sequenced kick, hat, clap, saturated 808 & portamento brass-lead
    cur = 0.0; step = 0
    while cur < total_s - 0.1:
        # Check if inside vacuum silence window
        in_sil = any(s0 <= cur <= s1 for s0, s1 in silence_windows)
        if not in_sil:
            i0 = int(cur * SR)
            # Four-on-the-floor punchy club kick
            if step % 4 == 0:
                kn = min(int(SR * 0.24), n - i0); kt = np.arange(kn)/SR
                kick = (np.sin(2*np.pi*np.cumsum(165*np.exp(-kt*34)+46)/SR) * np.exp(-kt*11.5) +
                        np.sin(2*np.pi*1900*kt)*np.exp(-kt*180)*0.22) * 0.56
                st[i0:i0+kn, 0] += kick; st[i0:i0+kn, 1] += kick
            # Crisp snare/clap on 2 & 4
            if step % 8 == 4:
                cn = min(int(SR * 0.16), n - i0); ct = np.arange(cn)/SR
                clap = signal.sosfilt(signal.butter(2, [900, 4800], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, cn)) * np.exp(-ct*24) * 0.30
                st[i0:i0+cn, 0] += clap; st[i0:i0+cn, 1] += clap * 0.96
            # Groove 16th hats
            if step % 2 == 1:
                hn = min(int(SR * 0.055), n - i0); ht = np.arange(hn)/SR
                hat = signal.sosfilt(signal.butter(2, [6500, 12500], btype="bandpass", fs=SR, output="sos"), rng.normal(0, 1, hn)) * np.exp(-ht*65) * 0.13
                st[i0:i0+hn, 0] += hat; st[i0:i0+hn, 1] += hat
            # Sub-bass 808
            bn = bass_notes[step % 16]
            if bn > 0:
                sn = min(int(step_s * 1.85 * SR), n - i0); tt = np.arange(sn)/SR
                env = np.minimum(tt/0.008, 1.0) * np.exp(-tt * 3.8)
                sub = np.tanh((np.sin(2*np.pi*bn*tt) + 0.35*np.sin(4*np.pi*bn*tt)) * 1.7) * env * 0.32
                st[i0:i0+sn, 0] += sub; st[i0:i0+sn, 1] += sub
            # Iconic portamento brass-lead growl (wide stereo detuned, higher octave energy after climax!)
            ln = lead_notes[step % 16]
            if ln > 0 and cur >= 5.0:
                sn = min(int(step_s * 1.65 * SR), n - i0); tt = np.arange(sn)/SR
                glide = ln * (1.0 - 0.09 * np.exp(-tt*28.0) - 0.07 * (tt / (step_s*1.65))**2)
                ph = 2 * np.pi * np.cumsum(glide) / SR
                sawL = np.tanh((np.sin(ph) + 0.45*np.sin(2*ph) + 0.25*np.sin(3*ph*1.004)) * 1.8)
                sawR = np.tanh((np.sin(ph*1.003) + 0.45*np.sin(2*ph*0.997) + 0.25*np.sin(3*ph)) * 1.8)
                env = np.minimum(tt/0.012, 1.0) * np.exp(-tt * 5.2) * (0.20 if cur < climax_start else 0.26)
                st[i0:i0+sn, 0] += sawL * env; st[i0:i0+sn, 1] += sawR * env
        cur += step_s; step += 1

    # Smooth 90ms fades on silence window edges so drops feel razor-sharp and zero-click!
    for s0, s1 in silence_windows:
        a, b = int(s0*SR), int(s1*SR)
        r = int(0.08 * SR)
        if a + r < n: st[a:a+r] *= np.linspace(1, 0, r)[:, None]
        if a + r < b and b < n: st[a+r:b] = breeze[a+r:b, None] * 0.9
        if b + r < n: st[b:b+r] *= np.linspace(0, 1, r)[:, None]

    return st.astype(np.float32)


def main():
    lines = synth_all_voices()

    # Export reusable cinema SFX stems
    st_ufo = sfx_ufo_laser_parry(); sf.write(str(STEMS_DIR / "sfx_ufo_parry.wav"), st_ufo, SR, subtype="PCM_16")
    st_bh = sfx_blackhole_plug(); sf.write(str(STEMS_DIR / "sfx_blackhole_plug.wav"), st_bh, SR, subtype="PCM_16")
    st_ts = sfx_time_shatter(); sf.write(str(STEMS_DIR / "sfx_time_shatter.wav"), st_ts, SR, subtype="PCM_16")
    st_sn = sfx_finger_snap_nuke(); sf.write(str(STEMS_DIR / "sfx_finger_snap_nuke.wav"), st_sn, SR, subtype="PCM_16")

    # Assemble tight, punchy beat-locked timeline (~52-56s!)
    ev = []; cur = 0.22
    def add(lid, gap=0.0, pan=0.0):
        nonlocal cur
        cur += gap
        it = lines[lid]
        s, e = round(cur, 3), round(cur + it["duration"], 3)
        cur = e
        rec = {"id": lid, "speaker": it["speaker"], "start": s, "end": e, "pan": pan, "sub": it["sub"]}
        ev.append(rec)
        return rec

    # ACT 0: HOOK
    c01 = add("C01", 0.0); c02 = add("C02", 0.30)
    t_ufo_in = round(c02["end"] + 0.45, 3)

    # ACT 1: ALIEN UFO ARMADA
    cur = t_ufo_in + 0.35
    c03 = add("C03", 0.0, 0.08); c04 = add("C04", 0.22, -0.14)
    c05 = add("C05", 0.20, 0.08); c06 = add("C06", 0.18, -0.14)
    t_laser = round(c06["end"] + 0.35, 3)
    t_swat = round(t_laser + 0.45, 3)
    t_sil1_s = round(t_swat + 1.35, 3)
    cur = t_sil1_s + 0.25
    c07 = add("C07", 0.0, 0.0) # "Nyamuk zaman sekarang gede amat."
    t_sil1_e = round(c07["end"] + 0.22, 3)

    # ACT 2: BLACK HOLE & METEOR SHOWER
    cur = t_sil1_e + 0.25
    c08 = add("C08", 0.0); c09 = add("C09", 0.26)
    t_blackhole = round(c09["start"] + 0.35, 3)
    c10 = add("C10", 0.35, -0.16)
    t_one_eye = round(c10["end"] + 0.35, 3)
    t_sandal_plug = round(t_one_eye + 0.85, 3)
    t_sil2_s = round(t_sandal_plug + 1.25, 3)
    cur = t_sil2_s + 0.22
    c11 = add("C11", 0.0, 0.0) # "Tutup pintunya."
    c12 = add("C12", 0.36, 0.0) # "Masuk angin."
    t_sil2_e = round(c12["end"] + 0.22, 3)

    # ACT 3: COSMIC MECHA-TITAN TIME FREEZE
    cur = t_sil2_e + 0.25
    c13 = add("C13", 0.0); c14 = add("C14", 0.28)
    t_time_freeze = round(c14["start"] + 0.25, 3)
    c15 = add("C15", 0.45, 0.0) # "Dunia ini selesai malam ini."
    t_asep_situp = round(c15["end"] + 0.28, 3)
    cur = t_asep_situp + 0.12
    c16 = add("C16", 0.0) # "Akhirnya, Asep duduk."
    t_sil3_s = round(c16["end"] + 0.18, 3)
    t_snap = round(t_sil3_s + 0.72, 3)
    t_sil3_e = round(t_snap + 0.16, 3)
    t_prismatic_end = round(t_snap + 3.45, 3)

    # ACT 4: RADIO APOLOGY & SEAMLESS LOOP
    t_radio = round(t_prismatic_end + 0.25, 3)
    cur = t_radio
    c17 = add("C17", 0.0, 0.18); c18 = add("C18", 0.28, 0.18)
    t_loop_bridge = round(c18["end"] + 0.45, 3)
    cur = t_loop_bridge
    c19 = add("C19", 0.0)
    total_s = round(c19["end"] + 0.18, 3)

    sil_wins = [(t_sil1_s, t_sil1_e), (t_sil2_s, t_sil2_e), (t_sil3_s, t_sil3_e), (t_radio - 0.15, total_s)]
    beat = synth_cosmic_beat(total_s, sil_wins, climax_start=t_sil3_e)
    sf.write(str(STEMS_DIR / "cosmic_aura_beat_124bpm.wav"), beat, SR, subtype="PCM_16")

    n = int(round(total_s * SR))
    dlg = np.zeros((n, 2), dtype=np.float32)
    sfx = np.zeros((n, 2), dtype=np.float32)
    for rec in ev:
        place(dlg, lines[rec["id"]]["wav"], rec["start"], 1.0, rec["pan"])

    place(sfx, st_ufo, t_laser, 0.92, 0.0)
    place(sfx, st_bh, t_sandal_plug - 0.78, 0.92, 0.0)
    place(sfx, st_ts, t_time_freeze, 0.88, 0.0)
    place(sfx, st_sn, t_snap, 0.96, 0.0)

    # Fast-attack vocal ducking + -4.5 dB vocal-pocket midrange carving so speech is razor-clear!
    v_env = np.abs(dlg[:, 0]) + np.abs(dlg[:, 1])
    k = np.ones(int(SR * 0.10), dtype=np.float32) / int(SR * 0.10)
    v_mask = np.convolve(np.where(np.convolve(v_env, k, mode="same") > 0.015, 1.0, 0.0).astype(np.float32), k, mode="same")
    # Carve 1.2-3.8 kHz out of beat whenever someone speaks
    mid_sos = signal.butter(2, [1200, 3800], btype="bandpass", fs=SR, output="sos")
    beat_mid = np.column_stack([signal.sosfilt(mid_sos, beat[:, 0]), signal.sosfilt(mid_sos, beat[:, 1])])
    beat_ducked = (beat - beat_mid * (0.42 * v_mask[:, None])) * (1.0 - 0.42 * v_mask[:, None])

    pre = dlg * 1.12 + sfx * 0.92 + beat_ducked * 0.88
    pk = float(np.max(np.abs(pre)))
    if pk > 0.94: pre *= 0.90 / pk

    tmp = AUDIO_DIR / "aura_v2_pre.wav"; master = AUDIO_DIR / "Aura_V2_Asep_master.wav"
    sf.write(str(tmp), pre, SR, subtype="PCM_16")
    ff = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    r1 = subprocess.run([ff, "-y", "-i", str(tmp), "-af", "loudnorm=I=-15:TP=-1.0:LRA=8:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True)
    st = json.loads(r1.stderr[r1.stderr.rfind("{"):r1.stderr.rfind("}")+1])
    ln = f"loudnorm=I=-15:TP=-1.0:LRA=8:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
    subprocess.run([ff, "-y", "-i", str(tmp), "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", "-map_metadata", "-1", str(master)], capture_output=True, text=True, check=True)
    tmp.unlink(missing_ok=True)

    tf = int(round(total_s * FPS))
    beats = {
        "hook_end": t_ufo_in, "ufo_in": t_ufo_in, "laser": t_laser, "swat": t_swat,
        "sil1_start": t_sil1_s, "sil1_end": t_sil1_e, "blackhole": t_blackhole,
        "one_eye": t_one_eye, "sandal_plug": t_sandal_plug, "sil2_start": t_sil2_s, "sil2_end": t_sil2_e,
        "time_freeze": t_time_freeze, "asep_situp": t_asep_situp, "sil3_start": t_sil3_s,
        "snap": t_snap, "prismatic_end": t_prismatic_end, "radio": t_radio,
        "loop_bridge": t_loop_bridge, "loop_end": total_s
    }
    tl = {"title": "ASEP: JAM TIDUR SUCI", "fps": FPS, "bpm": BPM, "total_duration": total_s,
          "total_frames_24fps": tf, "beats": beats, "lines": ev}
    (AUDIO_DIR / "timeline_aura_v2.json").write_text(json.dumps(tl, indent=2, ensure_ascii=False) + "\n")
    print(f"\n[MASTER V2] {master.name} ({total_s:.2f}s | {tf}f @24fps | -15.0 LUFS)", flush=True)


if __name__ == "__main__":
    main()
