"""parse_naskah.py 02 -> Part-02/Audio/lines_p02.json. Teks persis dari naskah; hanya singkatan difonetikkan (aturan suara)."""
import json, re, sys
from pathlib import Path
N = sys.argv[1]; SB = Path(__file__).resolve().parents[1]; A = SB/f"Part-{N}/Audio"; [(A/d).mkdir(parents=True, exist_ok=True) for d in ("takes", "clips", "stems", "anchors")]
SPK = {"Narator": "narator", "Damar": "damar", "Om Aris": "aris", "Bagas": "bagas", "Pak Hendra": "hendra", "Bang Asep": "asep"}; out = []
NAR = json.loads((A/"narator_instruct.json").read_text()) if (A/"narator_instruct.json").exists() else {}
C = json.loads((SB/f"P{N}_shots_and_beats_contract.json").read_text()); shot = {l: s["id"] for s in C["shots"] for l in s["lines"]}
for ln in (SB/f"Naskah-P{N}.md").read_text().splitlines():
    if m := re.match(r"- \*\*`(L\d+)` · ([^:*]+?):?\*\*", ln):
        if m[2] not in SPK: raise SystemExit("tokoh? "+m[2])
        t = re.findall(r'`"([^"`]+)"`', ln)[-1]; i = re.search(r'instruct: `"(.+?)"`', ln)
        out.append(dict(id=m[1], shot=shot[m[1]], speaker=SPK[m[2]], instruct=i[1] if i else NAR.get(m[1], "Suara narator pria tenang, dingin, misterius, tempo rapat"), tts_text=re.sub(r"\bCCTV\b", "si si tivi", t)))
    if m := re.search(r"`sub_id`: `(.+)`\s*$", ln): out[-1]["sub_id"] = m[1]
    if m := re.search(r"`sub_en`: \*(.+)\*\s*$", ln): out[-1]["sub_en"] = m[1]
assert [o["id"] for o in out] == [f"L{i+1:02d}" for i in range(12)] and all(len(o) == 7 for o in out), out
for o in out: assert "..." not in o["tts_text"] and not re.search(r"\b[A-Z]{3,}\b", o["tts_text"]), o["tts_text"]
(A/f"lines_p{N}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); print(len(out), "baris", sum(len(re.findall("[aiueo]", o["tts_text"].lower())) for o in out), "suku kata"); [print(o["id"], o["speaker"], "|", o["tts_text"]) for o in out]
