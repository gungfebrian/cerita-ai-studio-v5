"""Ep2 voices: edge-tts dry anchor -> VoxCPM2-4bit takes (cached per line+seed). Usage: voices_ep2.py [--seeds a,b,c] [--only L01,L02]"""
import argparse, asyncio, gc, hashlib, json, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
A = Path(__file__).resolve().parent; EP = A.parent; ROOT = EP.parent
C = json.loads((EP/"beat_contract_ep2.json").read_text()); SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument("--seeds", default="11,22,33,44"); ap.add_argument("--only", default="")
a = ap.parse_args(); only = set(filter(None, a.only.split(",")))
async def edge(v, out):
    import edge_tts
    for k in range(5):
        try:
            await edge_tts.Communicate(v["anchor"], voice=v["edge"], rate=v["rate"], pitch=v["pitch"]).save(str(out.with_suffix(".mp3")))
            break
        except Exception as e:
            print("retry", e); await asyncio.sleep(.6*(k+1))
    subprocess.run(["ffmpeg","-y","-i",str(out.with_suffix(".mp3")),"-ar","48000","-ac","1",str(out)], check=True, capture_output=True)
    out.with_suffix(".mp3").unlink()
for n, v in C["voices"].items():
    p = A/"anchors"/f"{n}.wav"
    if p.exists(): continue
    if "reuse" in v: shutil.copy2(ROOT/"Assets/Audio-V4/anchors"/v["reuse"], p)
    else: asyncio.run(edge(v, p))
    print("[ANCHOR]", n, round(sf.info(str(p)).duration, 2), flush=True)
def trim(w):
    win = 1200; r = np.sqrt(np.convolve(w**2, np.ones(win)/win, "same")+1e-12); act = np.where(r > r.max()*10**(-48/20))[0]
    pad = int(.115*SR); o = w[max(0, act[0]-pad):act[-1]+pad].copy(); f = 384
    o[:f] *= np.linspace(0,1,f); o[-f:] *= np.linspace(1,0,f); return o
jobs = []
cf = A/"takes"/"cache.json"; cache = json.loads(cf.read_text()) if cf.exists() else {}
for l in C["lines"]:
    if only and l["id"] not in only: continue
    for s in map(int, a.seeds.split(",")):
        k = f"{l['id']}_s{s}"; sig = hashlib.sha256(json.dumps([l["speaker"], C["voices"][l["speaker"]], l["act"], l["tts"], s]).encode()).hexdigest()[:16]
        if cache.get(k) != sig or not (A/"takes"/f"{k}.wav").exists(): jobs.append((l, s, k, sig))
print(len(jobs), "takes to generate", flush=True)
if jobs:
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    m = load_model("mlx-community/VoxCPM2-4bit")
    for l, s, k, sig in jobs:
        t = time.time(); mx.random.seed(s*1009+int(l["id"][1:]))
        ch = [np.array(r.audio, dtype=np.float32).reshape(-1) for r in m.generate(text=f"({l['act']}){l['tts']}", ref_audio=str(A/"anchors"/f"{l['speaker']}.wav"), cfg_value=2.0, inference_timesteps=20, max_tokens=400)]
        w = trim(np.concatenate(ch)); sf.write(str(A/"takes"/f"{k}.wav"), w, SR, subtype="PCM_24"); cache[k] = sig
        cf.write_text(json.dumps(cache, indent=1)); print(f"[TAKE] {k} {w.size/SR:.2f}s gen {time.time()-t:.1f}s", flush=True)
        mx.clear_cache(); gc.collect()
