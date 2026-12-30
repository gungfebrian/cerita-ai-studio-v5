"""Audisi suara P01 Sh06. jangkar -> take VoxCPM2 -> ukur Whisper. Tidak menulis di luar folder ini."""
import asyncio, gc, hashlib, json, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
D = Path(__file__).resolve().parent; ROOT = D.parents[4]; SR = 48000; MODEL = "mlx-community/VoxCPM2-4bit"
SB = ROOT/"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat"; assert SB.is_dir(), SB
TB = "Santai aja, Yah, semuanya udah aku urus dari kemarin. Ayah nggak usah khawatir, pokoknya percaya aja sama aku."
TN = "Tidak ada yang curiga malam itu. Semua berkas sudah rapi di atas meja, dan hujan belum juga berhenti."
EDGE = {"bagas_ardi": ("id-ID-ArdiNeural", "+12%", "+6Hz", TB), "narator_ardi": ("id-ID-ArdiNeural", "+8%", "-6Hz", TN)}
LB = "Si si tivi depan sudah beres sejak bulan lalu, Yah. Besok pagi biar Bagas yang bujuk Damar pelan-pelan."
LN = "Itu Bagas, sepupu yang paling keras menangis sambil memeluk bahu Damar di pemakaman ayahnya."
# LL mengubah susunan kata naskah, hanya untuk audisi sampai Gung setuju
LL = "Si si tivi depan udah beres dari bulan lalu, Yah. Besok pagi biar Bagas aja yang bujuk Damar. Pelan-pelan."
IB = "Pria muda Jakarta ngobrol santai dengan ayahnya, pelan, licik, sedikit tersenyum"
IN = "Pria Indonesia bercerita dengan suara rendah dan tenang, seperti mengobrol ke satu orang"
# nama: (teks, arahan, jangkar, pakai transkrip jangkar?)
JOBS = {
 "bagas_ardi": (LB, IB, "bagas_ardi", False), "bagas_ardi_lanjut": (LB, None, "bagas_ardi", True), "bagas_asli": (LB, IB, None, False),
 "narator_ardi": (LN, IN, "narator_ardi", False), "narator_ardi_lanjut": (LN, None, "narator_ardi", True), "narator_asli": (LN, IN, None, False),
 "bagas_desain": (LB, "Suara laki-laki muda, agak berat, ngobrol santai sama ayahnya sambil senyum licik", None, False),
 "bagas_lisan": (LL, IB, "bagas_ardi", False), "bagas_desain_lisan": (LL, "Suara laki-laki muda, agak berat, ngobrol santai sama ayahnya sambil senyum licik", None, False),
 "narator_desain": (LN, "Suara laki-laki dewasa, rendah dan hangat, bercerita santai ke satu teman", None, False)}
def trim(w):
    r = np.sqrt(np.convolve(w**2, np.ones(1200)/1200, "same")+1e-12); a = np.where(r > r.max()*10**(-48/20))[0]; p = int(.115*SR)
    o = w[max(0, a[0]-p):a[-1]+p].copy(); f = 384; o[:f] *= np.linspace(0, 1, f); o[-f:] *= np.linspace(1, 0, f); return o
def anchors():
    import edge_tts
    for n, (v, rate, pitch, t) in EDGE.items():
        f = D/f"jangkar/{n}.wav"
        if f.exists(): continue
        asyncio.run(edge_tts.Communicate(t, voice=v, rate=rate, pitch=pitch).save(str(f.with_suffix(".mp3"))))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f.with_suffix(".mp3")), "-ar", "48000", "-ac", "1", str(f)], check=True); f.with_suffix(".mp3").unlink(); print("jangkar", n, flush=True)
def takes(seeds, only=None):
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    m = load_model(MODEL)
    for s in seeds:
        for n, (text, ins, anc, cont) in JOBS.items():
            if only and n not in only: continue
            f = D/f"take/{n}_s{s}.wav"
            if f.exists(): continue
            k = {}; w = str(D/f"jangkar/{anc}.wav")
            if anc: k["ref_audio"] = w
            if cont: k.update(prompt_audio=w, prompt_text=EDGE[anc][3]+" ")
            t = time.time(); mx.random.seed(s*1009)
            x = np.concatenate([np.array(r.audio, dtype=np.float32).reshape(-1) for r in m.generate(text=(f"({ins})" if ins else "")+text, cfg_value=2.0, inference_timesteps=20, max_tokens=400, **k)])
            x = trim(x); sf.write(str(f), x, SR, subtype="PCM_24"); print(f.name, round(len(x)/SR, 2), "dtk, dibuat", round(time.time()-t, 1), flush=True); mx.clear_cache(); gc.collect()
def ukur():
    sys.argv = ["score", "01"]; sys.path.insert(0, str(SB/"Mesin-Audio")); import score, mlx.core as mx
    from mlx_audio.stt.models.whisper.audio import log_mel_spectrogram, pad_or_trim
    W = score.wsp.load(); A = SB/"Part-01/Audio"; out = {}
    L = {"lama_bagas(V5)": (A/"clips/L12.wav", LB), "pilot_bagas(Codex)": (ROOT/"Studio/Engine-V6-Lab/Batch-V6.1/P01/L12.wav", LB), "lama_narator": (A/"clips/L11.wav", LN)}
    L |= {f.stem: (f, LN if f.stem.startswith("narator") else LL if "lisan" in f.stem else LB) for f in sorted((D/"take").glob("*.wav"))}
    for n, (f, text) in L.items():
        w, sr = sf.read(str(f), dtype="float32"); w = w if w.ndim == 1 else w.mean(1); heard, ws = score.wsp.transcribe(W, w)
        x = np.convolve(w, np.ones(3)/3, "same")[::3]; mel = pad_or_trim(log_mel_spectrogram(mx.array(x), n_mels=128, padding=480000), 3000, axis=-2).astype(mx.float16)
        _, p = W.detect_language(mel); p = p if isinstance(p, dict) else p[0]; h, sd = score.f0(w, sr)
        out[n] = dict(cakupan=round(score.cov(score.norm(text), score.norm(heard)), 2), indo=round(float(p["id"]), 3), lain=sorted(((k, round(float(v), 3)) for k, v in p.items() if k != "id"), key=lambda q: -q[1])[:2], dtk=round(len(w)/sr, 2), f0=round(h), variasi_nada=round(sd, 1), dengar=heard, kata=ws)
        print(f"{n:28}", {k: v for k, v in out[n].items() if k != "kata"}, flush=True)
    (D/"ukur.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
if __name__ == "__main__":
    {"jangkar": anchors, "take": lambda: takes([int(x) for x in sys.argv[2].split(",")], sys.argv[3:]), "ukur": ukur}[sys.argv[1]]()
