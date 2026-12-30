"""Menyiapkan timeline+kata untuk Studio/Alat/mux_subtitles_ffmpeg.py: gaya studio, dan baris kosong di `sub` = ganti halaman."""
import json, sys; from pathlib import Path
A = Path(__file__).resolve().parents[1]/"Audio"; out = Path(sys.argv[1]); tl = json.loads((A/"timeline_ep2.json").read_text()); W = {l["id"]: l["words"] for l in json.loads((A/"word_timestamps_ep2.json").read_text())["lines"]}
ST = {"parkir": "narator", "bos": "boss_gold", "asep": "asep_jomok", "dedi": "dedi_italic"}; L = []; WL = []
for l in tl["lines"]:
    k = 0; ws = W[l["id"]]; pg = l["sub"].split("\n\n")
    for i, p in enumerate(pg):
        n = len(p.split()); s = ws[k:k+n]; k += n; d = f"{l['id']}-{i}"
        L.append(dict(id=d, sub=p, subtitle_style_key="hook_gold_bar" if l["id"] == "L01" else ST[l["style"]], start=l["start"] if i == 0 else s[0]["start"], end=(l["end"]+.12) if k == len(ws) else ws[k]["start"])); WL.append(dict(id=d, words=s))
    assert k == len(ws), l["id"]
for a, b in zip(L, L[1:]): a["end"] = min(a["end"], b["start"])
(out/"tl_v5.json").write_text(json.dumps({"lines": L})); (out/"words_v5.json").write_text(json.dumps({"lines": WL}))
