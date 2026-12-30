"""Final-gate: re-transcribe processed clips, coverage >=.85, export word_timestamps 1:1 with on-screen text."""
import json, re, sys
from difflib import SequenceMatcher
from pathlib import Path
import soundfile as sf, wsp
src = (Path(__file__).parent/"score_takes.py").read_text(); ns = {"re": re}; exec("NUM"+src.split("\nNUM")[1].split("def f0")[0], ns); norm = ns["norm"]
A = Path(__file__).resolve().parent; tl = json.loads((A/"timeline_ep2.json").read_text()); W = wsp.load(); out = []; bad = []
syl = lambda w: max(1, len(re.findall("[aiueo]", w.lower())))
for l in tl["lines"]:
    w, _ = sf.read(str(A/"clips"/f"{l['id']}.wav")); heard, ws = wsp.transcribe(W, w); disp = l["sub"].split(); ex = [norm(d)[0] for d in disp]; ht = []
    mg = []
    for q in ws:
        if mg and re.match(r"^[.,]?\d", q["word"]) and re.search(r"(\d|rp\.?)$", mg[-1]["word"].lower()): mg[-1]["word"] += q["word"]; mg[-1]["e"] = q["e"]
        else: mg.append(dict(q))
    for q in mg:
        k = norm(q["word"]); tot = max(1, sum(map(syl, k))); t = q["s"]
        for z in k: d = (q["e"]-q["s"])*syl(z)/tot; ht.append((z, t, t+d)); t += d
    sm = SequenceMatcher(None, ex, [h[0] for h in ht]); cov = sum(b.size for b in sm.get_matching_blocks())/max(len(ex), len(ht)); tm = [None]*len(ex)
    for b in sm.get_matching_blocks():
        for i in range(b.size): tm[b.a+i] = ht[b.b+i][1:]
    dur = l["end"]-l["start"]
    for i in range(len(tm)):
        if tm[i] is None: p = tm[i-1][1] if i else 0.05; nx = next((t[0] for t in tm[i+1:] if t), dur); tm[i] = (p, max(p+.1, nx))
    ok = cov >= .85; bad += [] if ok else [l["id"]]; print("PASS" if ok else "FAIL", l["id"], round(cov, 2), heard)
    out.append(dict(id=l["id"], coverage=round(cov, 2), qc_pass=ok, words=[dict(word=d, start=round(l["start"]+max(0, a), 3), end=round(l["start"]+min(dur, b), 3)) for d, (a, b) in zip(disp, tm)]))
(A/"word_timestamps_ep2.json").write_text(json.dumps(dict(all_passed=not bad, lines=out), indent=1, ensure_ascii=False)); sys.exit(2 if bad else 0)
