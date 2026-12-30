"""Naskah-E03 -> lines_e03.json (teks suara, subtitel, instruksi, jeda) + header mikro. Naskah = sumber kebenaran."""
import json, re, sys; from pathlib import Path
A = Path(__file__).resolve().parent; N = (A.parent/"Naskah-E03-MimpiDemam.md").read_text(); W = {"Bang Asep": "asep", "Suara Tanah": "tanah", "Dedi": "dedi", "Narator": "narator"}; L, H = [], {}
for k, s in enumerate(re.split(r"\n### SHOT \d+ ", N)[1:], 1):
    H[f"Sh{k:02d}"] = re.search(r"Micro-Header Atas:\*\* `(.+?)`", s)[1]
    for b in re.split(r"\n  - \*\*`(?=L\d\d` · )", s)[1:]:
        g = lambda key: re.search(rf"`{key}`: (.+)", b)[1].split(" *(")[0].strip().strip("`*").strip().strip('"')
        raw = re.search(r"`sub_id`: `(.+?)`", b)[1]
        L.append(dict(id=b[:3], shot=f"Sh{k:02d}", speaker=W[re.search(r"· (.+?)\*\*", b)[1].strip()], instruct=re.search(r'instruct: `"(.+?)"`', b)[1], tts_text=re.search(r'`tts_text`: `"(.+?)"`', b)[1], sub_id=raw.replace('"', ""), sub_en=re.search(r'`sub_en`: \*"?(.+?)"?\*\s*$', b, re.M)[1], pause=float(re.search(r"`pause_after_sec`: `([\d.]+)`", b)[1])))
(A/"lines_pe03.json").write_text(json.dumps(L, indent=1, ensure_ascii=False)); (A/"headers.json").write_text(json.dumps(H, indent=1, ensure_ascii=False))
assert [l["id"] for l in L] == [f"L{i:02d}" for i in range(1, 11)]
for l in L: assert "..." not in l["tts_text"] and not re.search(r"\b[A-Z]{3,}\b", l["tts_text"].replace("KTP", "")), l["id"]
if __name__ == "__main__": print(H); [print(l) for l in L]
