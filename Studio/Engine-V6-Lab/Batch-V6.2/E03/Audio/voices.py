"""Jangkar edge-tts kering -> take VoxCPM2-4bit (cfg 2.0, 20 langkah), trim -48 dB + pad 115 ms, cache SHA-256 per take."""
import argparse, asyncio, gc, hashlib, json, subprocess, time
from pathlib import Path
import numpy as np, soundfile as sf
SR = 48000; MODEL = "mlx-community/VoxCPM2-4bit"
C = json.loads((Path(__file__).resolve().parents[1]/"E03_MimpiDemam_shots_and_beats_contract.json").read_text())["voices"]; ANK = Path(__file__).resolve().parents[5]/"Aura-Video/Assets/Audio-V4/anchors"
V = {n: (dict(wav=str(ANK/v["reuse"])) if "reuse" in v else dict(edge=v["edge"], rate=v["rate"], pitch=v["pitch"], anchor=v["anchor"])) for n, v in C.items()}
ap = argparse.ArgumentParser(); ap.add_argument("--seeds", default="11,22,33"); ap.add_argument("--only", default=""); a = ap.parse_args(); only = set(filter(None, a.only.split(","))); A = Path(__file__).resolve().parent; LN = json.loads((A/"lines_pe03.json").read_text()); who = {l["speaker"] for l in LN}
async def edge(v, out):
    import edge_tts
    for k in range(5):
        try: await edge_tts.Communicate(v["anchor"], voice=v["edge"], rate=v["rate"], pitch=v["pitch"]).save(str(out.with_suffix(".mp3"))); break
        except Exception as e: print("ulang", e, flush=True); await asyncio.sleep(1+k)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out.with_suffix(".mp3")), "-ar", "48000", "-ac", "1", str(out)], check=True); out.with_suffix(".mp3").unlink()
for n, v in V.items():
    if n not in who or "wav" in v: continue
    p = A/"anchors"/f"{n}_{hashlib.sha256(json.dumps(v).encode()).hexdigest()[:8]}.wav"; v["wav"] = str(p)
    if not p.exists(): asyncio.run(edge(v, p)); print("[JANGKAR]", n, round(sf.info(str(p)).duration, 2), flush=True)
def trim(w):
    win = 1200; r = np.sqrt(np.convolve(w**2, np.ones(win)/win, "same")+1e-12); act = np.where(r > r.max()*10**(-48/20))[0]
    pad = int(.115*SR); o = w[max(0, act[0]-pad):act[-1]+pad].copy(); f = 384; o[:f] *= np.linspace(0, 1, f); o[-f:] *= np.linspace(1, 0, f); return o
cf = A/"takes"/"cache.json"; cache = json.loads(cf.read_text()) if cf.exists() else {}; jobs = []
for l in LN:
    if only and l["id"] not in only: continue
    for s in map(int, a.seeds.split(",")):
        k = f"{l['id']}_s{s}"; sig = hashlib.sha256(json.dumps([MODEL, Path(V[l["speaker"]]["wav"]).name, l["instruct"], l["tts_text"], s, 2.0, 20]).encode()).hexdigest()[:16]
        if cache.get(k) != sig or not (A/"takes"/f"{k}.wav").exists(): jobs.append((l, s, k, sig))
print(len(jobs), "take", flush=True)
if jobs:
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    m = load_model(MODEL)
    for l, s, k, sig in jobs:
        t = time.time(); mx.random.seed(s*1009+int(l["id"][1:]))
        ch = [np.array(r.audio, dtype=np.float32).reshape(-1) for r in m.generate(text=f"({l['instruct']}){l['tts_text']}", ref_audio=V[l["speaker"]]["wav"], cfg_value=2.0, inference_timesteps=20, max_tokens=400)]
        w = trim(np.concatenate(ch)); sf.write(str(A/"takes"/f"{k}.wav"), w, SR, subtype="PCM_24"); cache[k] = sig; cf.write_text(json.dumps(cache, indent=1))
        print(f"[TAKE] {k} {w.size/SR:.2f}s gen {time.time()-t:.1f}s", flush=True); mx.clear_cache(); gc.collect()
