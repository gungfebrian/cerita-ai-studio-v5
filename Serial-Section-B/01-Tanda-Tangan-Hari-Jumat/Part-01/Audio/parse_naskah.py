"""Naskah-P01.md -> lines_p01.json (teks persis dari naskah, tidak diketik ulang)."""
import json, re
from pathlib import Path
A = Path(__file__).resolve().parent; t = (A.parents[1]/"Naskah-P01.md").read_text(); out = []; shot = None
SPK = {"Narator": "narator", "Damar": "damar", "Om Aris": "aris", "Bagas": "bagas"}
for ln in t.splitlines():
    if m := re.match(r"### SHOT (\d+)", ln): shot = f"Sh{m[1]}"
    if m := re.search(r"\*\*`(L\d+)` · (Narator|Damar|Om Aris|Bagas)", ln):
        out.append(dict(id=m[1], shot=shot, speaker=SPK[m[2]], instruct=re.search(r'instruct: `"(.+?)"`', ln)[1]))
    for k in ("tts_text", "sub_id"):
        if m := re.search(rf"`{k}`: `(.+)`\s*$", ln): out[-1][k] = m[1].strip('"') if k == "tts_text" else m[1]
    if m := re.search(r"`sub_en`: \*(.+)\*\s*$", ln): out[-1]["sub_en"] = m[1]
    if m := re.search(r"`pause_after_sec`: `([\d.]+)`", ln): out[-1]["pause_after_sec"] = float(m[1])
assert len(out) == 16 and all(len(o) == 8 for o in out), out
for o in out: assert "..." not in o["tts_text"]
(A/"lines_p01.json").write_text(json.dumps(out, indent=1, ensure_ascii=False)); print(len(out), "baris OK", sum(len(re.findall("[aiueo]", o["tts_text"].lower())) for o in out), "suku kata")
