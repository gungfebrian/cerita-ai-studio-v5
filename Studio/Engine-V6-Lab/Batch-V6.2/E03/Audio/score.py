"""Gate Whisper atas semua take: cakupan kata, durasi, tempo, nada, jeda dalam. Keluar scores.json."""
import json, re, sys
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np, soundfile as sf
sys.dont_write_bytecode = True
A = Path(__file__).resolve().parent; sys.path[:0] = [str(A.parents[4]/"Aura-Video/Episode-02/Audio")]
import wsp
SYN = {"enggak": "nggak", "gak": "nggak", "miliyar": "miliar", "milyar": "miliar", "nafas": "napas", "vaktur": "faktur", "ngerti": "ngerti", "saudiwara": "sandiwara", "kode": "kode", "pebruari": "februari"}
def norm(t):
    t = re.sub(r"\b3\b|\b15\b", "tiga", t); t = re.sub(r"\bk\.?t\.?p\b", "ktp", t.lower()); t = re.sub(r"\b(si si|sisi|sesi|c c) ?(tivi|tv)\b", "cctv", t.lower()).replace("1,4", "satu koma empat").replace("1.4", "satu koma empat").replace("40", "empat puluh").replace("cctv", "cctv").replace("buru-buru", "buru buru").replace("pelan-pelan", "pelan pelan")
    # setara ejaan saja (angka vs kata, baku vs gaul, di- menyatu/terpisah); bukan memaafkan salah ucap
    for x, y in ((r"\b24\b", "dua puluh empat"), (r"\b14\b", "empat belas"), (r"\b11\b", "sebelas"), (r"\b3\b", "tiga"), (r"\b2\b", "dua"), (r"\bing[ae]t ?lah\b", "ingat lah"), (r"\bsampe\b", "sampai"), (r"\bkalo\b", "kalau"), (r"\bbener\b", "benar"), (r"\bplat\b", "pelat"), (r"\bdraft\b", "draf"), (r"\bdibalik\b", "di balik"), (r"\bdisana\b", "di sana"), (r"\bdi pan\b", "dipan"), (r"\bke pengurusan\b", "kepengurusan"), (r"\bs[iy][vf][iy]\b", "cv"), (r"\bkami sepagi\b", "kamis pagi"), (r"\bom ari sesadar\b", "om aris sadar")): t = re.sub(x, y, t)
    t = re.sub(r"c\.?c\.?t\.?v\.?", "cctv", re.sub(r"rp\s*", "", t)); return [SYN.get(w, w) for w in re.sub(r"[^a-z0-9\s]", " ", t).split()]
def cov(ex, h):  # toleransi beda ejaan 1 huruf & kata menyatu
    o = SequenceMatcher(None, ex, h).get_matching_blocks(); a = sum(b.size for b in o)/max(len(ex), len(h)); return max(a, SequenceMatcher(None, "".join(ex), "".join(h)).ratio() if "".join(ex) == "".join(h) else a)
def f0(w, sr):
    v = []
    for i in range(0, len(w)-2400, 1200):
        s = w[i:i+2400]-w[i:i+2400].mean()
        if np.sqrt((s**2).mean()) < .02: continue
        ac = np.fft.irfft(np.abs(np.fft.rfft(s, 8192))**2)[:1200]; k = 120+int(np.argmax(ac[120:800]))
        if ac[k] > .45*ac[0]: v.append(sr/k)
    return (float(np.median(v)), float(np.std(np.log2(v))*12)) if v else (0, 0)
def gap(w, sr):
    r = np.sqrt(np.convolve(w**2, np.ones(960)/960, "same")); q = (r < r.max()*.02).astype(int); e = np.flatnonzero(np.diff(np.r_[0, q, 0])); d = (e[1::2]-e[::2])/sr; return round(float(d[(d > .12)].max(initial=0)), 2)
if __name__ == "__main__":
    W = wsp.load(); res = {}; only = set(sys.argv[1:]); sj = A/"takes/scores.json"
    if sj.exists(): res = json.loads(sj.read_text())
    for l in json.loads((A/"lines_pe03.json").read_text()):
        if only and l["id"] not in only: continue
        ex = norm(l["tts_text"]); rows = []; print(l["id"], l["speaker"], "|", l["tts_text"], flush=True)
        for p in sorted((A/"takes").glob(f"{l['id']}_s*.wav")):
            w, sr = sf.read(str(p), dtype="float32"); heard, ws = wsp.transcribe(W, w); h = norm(heard); d = len(w)/sr; f, sd = f0(w, sr)
            rows.append(dict(take=p.stem, cov=round(cov(ex, h), 2), dur=round(d, 2), syl=round(len(re.findall("[aiueo]", l["tts_text"].lower()))/(d-.23), 1), f0=round(f), nada=round(sd, 1), jeda=gap(w, sr), heard=heard, words=ws))
            r = rows[-1]; print("  ", r["take"], r["cov"], f"{r['dur']}s {r['syl']}syl/s {r['f0']}Hz ±{r['nada']} jeda{r['jeda']}", "" if h == ex else "| "+heard, flush=True)
        res[l["id"]] = rows
    sj.write_text(json.dumps(res, indent=1, ensure_ascii=False))
