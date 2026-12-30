"""Satu kalimat Bagas (L02) dengan suara acuan yang sama seperti Episode 1. take 7,19,31 | ukur"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
D = Path(__file__).resolve().parent; sys.path.insert(0, str(D.parents[1]/"P01/suara"))
import importlib.util
q = importlib.util.spec_from_file_location("dasar", D.parents[1]/"P01/suara/buat.py"); dasar = importlib.util.module_from_spec(q); q.loader.exec_module(dasar)
L02 = "Mar, gue denger Om Aris mau bawa urusan utang solar itu ke bank. Lo masih pegang buku kas Bapak nggak? Sini biar gue amankan di tempat gue."
dasar.D = D; dasar.JOBS = {"L02_ardi": (L02, "Pria muda Jakarta ngobrol santai ke sepupunya, pelan, pura-pura peduli, sedikit tersenyum", "bagas_ardi", False)}
def ukur():
    import numpy as np, soundfile as sf
    sys.argv = ["score", "02"]; sys.path.insert(0, str(dasar.SB/"Mesin-Audio")); import score
    W = score.wsp.load(); out = {}
    for f in sorted((D/"take").glob("*.wav")):
        w, sr = sf.read(str(f), dtype="float32"); heard, ws = score.wsp.transcribe(W, w); h, sd = score.f0(w, sr)
        out[f.stem] = dict(cakupan=round(score.cov(score.norm(L02), score.norm(heard)), 2), dtk=round(len(w)/sr, 2), f0=round(h), variasi_nada=round(sd, 1), dengar=heard, kata=ws)
        print(f.stem, {k: v for k, v in out[f.stem].items() if k != "kata"}, flush=True)
    (D/"ukur.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
if __name__ == "__main__": {"take": lambda: dasar.takes([int(x) for x in sys.argv[2].split(",")]), "ukur": ukur}[sys.argv[1]]()
