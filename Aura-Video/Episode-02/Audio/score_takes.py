"""(jalankan dgn .venv-voxcpm; Whisper lokal via mlx_audio) Whisper gate over all takes. Picks best take/line (coverage>=.85), writes clips/Lxx.wav pick list + local word times."""
import json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"Studio/Alat"))
from difflib import SequenceMatcher
A = Path(__file__).resolve().parent; C = json.loads((A.parent/"beat_contract_ep2.json").read_text())
import wsp
W = wsp.load()
NUM = {"5000":"lima ribu","10000":"sepuluh ribu","20000":"dua puluh ribu","50000":"lima puluh ribu","2000":"dua ribu","8":"delapan","5":"lima","10":"sepuluh","20":"dua puluh","50":"lima puluh","2":"dua","8000000000":"delapan miliar"}
SYN = {"enggak":"nggak","gak":"nggak","ngga":"nggak","miliyar":"miliar","milyar":"miliar","woi":"woy","oi":"woy","dipanya":"dipannya","nafas":"napas","bank":"bang","bangk":"bang"}
def norm(t):
    t = re.sub(r"rp\s*(?=\d)", "", re.sub(r"(?<=\d)[.,](?=\d)", "", t.lower())); t = re.sub(r"[^a-z0-9\s]", " ", t); o = []
    for w in t.split():
        w = SYN.get(w, w); o += NUM.get(w, w).split()
    return o
def f0(w, sr):
    v = []
    for i in range(0, len(w)-2400, 1200):
        s = w[i:i+2400]-w[i:i+2400].mean()
        if np.sqrt((s**2).mean()) < .02: continue
        ac = np.fft.irfft(np.abs(np.fft.rfft(s, 8192))**2)[:1200]; k = 120+int(np.argmax(ac[120:800]))
        if ac[k] > .45*ac[0]: v.append(sr/k)
    return float(np.median(v)) if v else 0
res = {}
for l in C["lines"]:
    ex = norm(l["tts"]); rows = []
    for p in sorted((A/"takes").glob(f"{l['id']}_s*.wav")):
        w, sr = sf.read(str(p), dtype="float32")
        heard, ws = wsp.transcribe(W, w); h = norm(heard); cov = sum(b.size for b in SequenceMatcher(None, ex, h).get_matching_blocks())/max(len(ex), len(h))
        d = len(w)/sr; rate = len(re.findall(r"[aiueo]", l["tts"].lower()))/d
        rows.append(dict(take=p.stem, cov=round(cov, 2), dur=round(d, 2), syl=round(rate, 1), f0=round(f0(w, sr)), peak=round(float(abs(w).max()), 2), heard=heard, words=ws))
    res[l["id"]] = rows
    print(l["id"], l["speaker"], "|", l["tts"])
    for r in rows: print("   ", r["take"], r["cov"], f"{r['dur']}s", f"{r['syl']}syl/s", f"{r['f0']}Hz", r["peak"], "|", r["heard"])
(A/"takes"/"scores.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
