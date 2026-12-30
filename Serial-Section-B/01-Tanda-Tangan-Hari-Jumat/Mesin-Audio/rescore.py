"""Hitung ulang cakupan dari transkrip tersimpan (tanpa menjalankan Whisper lagi)."""
import sys; sys.dont_write_bytecode = True
from score import *
sj = A/"takes/scores.json"; d = json.loads(sj.read_text())
for l in json.loads((A/f"lines_p{N}.json").read_text()):
    if l["id"] in d:
        for r in d[l["id"]]: r["cov"] = round(cov(norm(l["tts_text"]), norm(r["heard"])), 2)
        print(l["id"], l["speaker"], " ".join(f"{r['take'][4:]}:{r['cov']}/{r['dur']}s/{r['f0']}Hz" for r in d[l["id"]]))
sj.write_text(json.dumps(d, indent=1, ensure_ascii=False))
