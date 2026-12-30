"""Jangkar edge-tts kering -> take VoxCPM2-4bit (cfg 2.0, 20 langkah), trim -48 dB + pad 115 ms, cache SHA-256 per take."""
import argparse, asyncio, gc, hashlib, json, subprocess, time
from pathlib import Path
import numpy as np, soundfile as sf
SB = Path(__file__).resolve().parents[1]; ROOT = SB.parents[1]; SR = 48000; MODEL = "mlx-community/VoxCPM2-4bit"
V = {
 "narator": dict(edge="en-US-AndrewMultilingualNeural", rate="+32%", pitch="-4Hz", anchor="Tidak ada yang curiga malam itu. Semua berkas sudah rapi di atas meja, dan hujan belum juga berhenti. Tapi ada satu angka yang tidak pernah cocok."),
 "damar": dict(edge="ko-KR-HyunsuMultilingualNeural", rate="+10%", pitch="-8Hz", anchor="Saya tidak marah. Saya cuma mencatat semuanya dengan rapi, dan menunggu waktu yang tepat."),
 "aris": dict(edge="en-US-BrianMultilingualNeural", rate="+20%", pitch="-10Hz", anchor="Sudahlah, tidak usah dipikirkan. Urusan seperti ini biar orang tua yang atur, kamu tinggal terima beres saja."),
 "bagas": dict(edge="en-AU-WilliamMultilingualNeural", rate="+12%", pitch="+4Hz", anchor="Santai saja, semuanya sudah aku urus dari kemarin. Kamu tidak usah khawatir, pokoknya percaya sama aku."),
 "hendra": dict(edge="id-ID-ArdiNeural", rate="-6%", pitch="-10Hz", anchor="Dari dulu saya cuma tukang bengkel. Tapi mesin tidak pernah bohong, dan saya juga tidak bisa pura-pura tidak tahu."),
 "asep": dict(wav=str(ROOT/"Aura-Video/Assets/Audio-V4/anchors/studio_asep.wav")),   # jangkar asli Asep, baca saja
}
ap = argparse.ArgumentParser(); ap.add_argument("part"); ap.add_argument("--seeds", default="11,22,33"); ap.add_argument("--only", default=""); a = ap.parse_args(); only = set(filter(None, a.only.split(","))); A = SB/f"Part-{a.part}/Audio"; LN = json.loads((A/f"lines_p{a.part}.json").read_text()); who = {l["speaker"] for l in LN}
async def edge(v, out):
    import edge_tts
    for k in range(5):
        try: await edge_tts.Communicate(v["anchor"], voice=v["edge"], rate=v["rate"], pitch=v["pitch"]).save(str(out.with_suffix(".mp3"))); break
        except Exception as e: print("ulang", e, flush=True); await asyncio.sleep(1+k)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out.with_suffix(".mp3")), "-ar", "48000", "-ac", "1", str(out)], check=True); out.with_suffix(".mp3").unlink()
for n, v in V.items():
    if n not in who or "wav" in v: continue
    p = SB/"Part-01/Audio/anchors"/f"{n}_{hashlib.sha256(json.dumps(v).encode()).hexdigest()[:8]}.wav"; v["wav"] = str(p)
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
