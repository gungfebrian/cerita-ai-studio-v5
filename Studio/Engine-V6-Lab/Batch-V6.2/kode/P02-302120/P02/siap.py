"""Kontrak gerak V6 Episode 2 -> job/NN.json: baju B, mangkuk terbuka, ujung kunci inggris Sh06 turun 3 cm (usulan QC Codex)."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True; P = Path(__file__).resolve().parent; LAB = P.parents[1]; sys.path.insert(0, str(LAB))
import render_orchestrator_v6 as r
ep = r.load_episode("SB01_P02"); (P/"job").mkdir(exist_ok=True)
for s in ep["shots"]:
    s.update(assets="Batch-V6.2/P02/aset", prop_file="Props_P02_open.blend"); n = 0
    if s["id"] == "Sh06":
        for k in s["cuts"][-1]["props"]["KunciInggris"]["path"]:
            if k[0] >= 300 and abs(k[1][2]-1.12) < 1e-6: k[1] = [*k[1][:2], 1.09]; n += 1
        assert n, "kunci terakhir Sh06 tidak ketemu"
    if s["id"] == "Sh02":  # L02 memakai suara Bagas baru: bentuk mulut ikut dialog hasil mixer
        U, awal = json.loads((P/"ucapan.json").read_text()), 188
        B = s["speech"]["Bagas"]
        for i in range(len(B)):
            who, v, bentuk = U.get(str(awal + i), ("", 0, "closed"))
            B[i] = [v, bentuk, "dialogue"] if who == "bagas" else [0, "closed", "silent"]
        assert sum(x[2] == "dialogue" for x in B) > 100, "ucapan Bagas tidak terbaca"
    (P/f"job/{s['id'][2:]}.json").write_text(json.dumps(dict(shot=s, solids=s["solids"], preview=False, lightweight=False, episode=True)))
print("job", len(ep["shots"]))
