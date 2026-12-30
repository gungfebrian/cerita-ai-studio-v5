"""Ep2 mix: picks -> DSP -> timeline -> SFX + koplo beat -> true-peak-safe master. Run with .venv-voxcpm python."""
import csv, json, math, re, subprocess
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal
A = Path(__file__).resolve().parent; C = json.loads((A.parent/"beat_contract_ep2.json").read_text()); SR = 48000; FPS = 24
PICK = dict(L01=22, L02=22, L03=22, L04=11, L05=44, L06=22, L07=11, L08=22, L09=44, L10=33, L11=11, L12=22, L13=22, L14=44, L15=22)
rng = np.random.default_rng(2026)
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "lowpass", fs=SR, output="sos"), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, "highpass", fs=SR, output="sos"), x)
def T(d): return np.arange(int(d*SR))/SR
def noise(n): return rng.normal(0, 1, n)
def sweep(f): return np.sin(2*np.pi*np.cumsum(f)/SR)
def verb(x, d=.9, wet=.25, fc=2600, dec=5.0, seed=1):
    r = np.random.default_rng(seed); t = T(d); ir = lp(r.normal(0, 1, t.size), fc)*np.exp(-t*dec); ir /= np.sqrt((ir**2).sum())
    c = signal.fftconvolve(x, ir); return np.pad(x, (0, c.size-x.size))*(1-wet*.4)+c*wet
# ---------- voices
def comp(x, th=.22, r=2.2):
    e = np.sqrt(np.convolve(x**2, np.ones(720)/720, "same")+1e-12); return x*np.where(e > th, (th+(e-th)/r)/np.maximum(e, 1e-9), 1)
def dsp(x, kind):
    x = x.astype(float)-x.mean()
    if kind == "asep": x = hp(x, 58); x = comp(x+.16*lp(x, 175), .25, 1.8)
    elif kind == "clean": x = comp(hp(x, 85))
    elif kind == "street": x = hp(x, 100); x = comp(x+.18*bp(x, 2200, 5000), .2, 2.6)
    elif kind == "small": x = comp(hp(x, 75), .24, 2.0)
    elif kind == "giant": x = hp(x, 45); x = verb(x+.45*lp(x, 130), 1.0, .30, 1900, 4.6, 9); x = comp(x, .2, 2.4)
    x *= .165/np.sqrt((x[np.abs(x) > .004]**2).mean()); pk = abs(x).max()
    return x*min(1, .9/pk)
V = {}
for l in C["lines"]:
    w, _ = sf.read(str(A/"takes"/f"{l['id']}_s{PICK[l['id']]}.wav")); y = dsp(w, l.get("dsp", C["voices"][l["speaker"]]["dsp"]))
    sf.write(str(A/"clips"/f"{l['id']}.wav"), y, SR, subtype="PCM_24"); V[l["id"]] = dict(y=y, d=len(w)/SR, l=l)
# ---------- timeline
B = {}; S = {}
def say(i, t): S[i] = (t, t+V[i]["d"]); return t+V[i]["d"]
B["prit0"] = .02; B["pop0"] = .06
e = say("L01", .50); B["T1"] = e+.55; B["chime"] = B["T1"]+.12; B["prit1"] = B["T1"]+1.45; B["T1b"] = B["prit1"]+.62
e = say("L02", B["T1b"]+.05); B["T1c"] = e+.02; e = say("L03", B["T1c"]+.10); B["T2"] = e+.25
e = say("L04", B["T2"]+.45); B["popA"] = e+.10; e = say("L05", B["popA"]+.32); B["T2c"] = e+.05; B["popB"] = B["T2c"]+.22
e = say("L06", B["popB"]+.30); B["sil1_s"] = e+.02; B["sil1_e"] = B["sil1_s"]+1.42; B["T3"] = B["sil1_e"]
e = say("L07", B["T3"]+1.65); B["T3b"] = e+.05; B["T3c"] = B["T3b"]+.8; e = say("L08", B["T3c"]+.12)
B["sil2_s"] = e+.25; B["eye"] = B["sil2_s"]+.95; e = say("L09", B["eye"]+.55); B["sil2_e"] = B["eye"]; B["T4b"] = e+.30
e = say("L10", B["T4b"]+1.5); B["T4c"] = S["L10"][0]-.22; B["T4d"] = e+.25; e = say("L11", B["T4d"]+.30); B["T5"] = e+.35
B["prit2"] = B["T5"]+.45; e = say("L12", B["prit2"]+.75); B["sil3_s"] = e+.08; B["sil3_e"] = B["sil3_s"]+1.05; B["fall"] = B["sil3_e"]; B["boom"] = B["fall"]+.95
B["T5c"] = B["boom"]+1.05; e = say("L13", B["T5c"]+.25); B["T6"] = e+.30; e = say("L14", B["T6"]+.45); e = say("L15", e+.35); B["T7"] = e+.10
end = B["T7"]+1.3; NF = int(math.ceil(end*FPS)); end = NF/FPS; B["end"] = end; N = int(round(end*SR))
B = {k: round(v, 3) for k, v in B.items()}
# ---------- sfx
def peluit(d, f=2950, tr=36, giant=False):
    t = T(d+.06); env = np.minimum(t/.008, 1)*np.clip((d+.03-t)/.03, 0, 1); q = np.tanh(3*np.sin(2*np.pi*tr*t))
    x = sweep(f*(1+.035*q))*.6+sweep(f*1.065*(1+.03*q))*.4; x = x*(.68+.32*q)+bp(noise(t.size), 1800, 6500)*.10; x *= env*.42
    if giant: x = x+sweep(f*.5*(1+.03*q))*env*.25; x = verb(x, 1.4, .5, 5000, 3.6, 4)
    return x
def boing(f0=170, f1=520, d=.28): t = T(d); return sweep(f0+(f1-f0)*(t/d)**.6+22*np.sin(2*np.pi*24*t))*np.exp(-t*8)*np.minimum(t/.004, 1)*.5
def chime(): t = T(1.3); f = lambda f0, a: np.where(t > a, sum(g*np.sin(2*np.pi*f0*k*(t-a)) for k, g in [(1, .5), (2, .18), (3, .08)])*np.exp(-np.maximum(t-a, 0)*4.2), 0); return (f(1318.5, 0)+f(1046.5, .32))*.34
def motor(d): 
    t = T(d); f = 62+58*np.minimum(t/.7, 1)+10*np.sin(2*np.pi*1.7*t); ph = np.cumsum(f)/SR
    x = signal.sawtooth(2*np.pi*ph)*.5+signal.sawtooth(2*np.pi*ph*2.01)*.3; x = lp(x, 1500)+bp(noise(t.size), 300, 1800)*.10*(1+np.sin(2*np.pi*ph)); return x*np.minimum(t/.06, 1)*np.clip((d-t)/.35, 0, 1)*.24
def clang(): t = T(.9); return (sum(np.sin(2*np.pi*f*t+i)*np.exp(-t*d) for i, (f, d) in enumerate([(412, 7), (687, 9), (1123, 11), (1810, 14), (2730, 18)]))*.14+bp(noise(t.size), 700, 7000)*np.exp(-t*30)*.3)
def whoosh(d=.45, lo=300, hi=3200): t = T(d); return bp(noise(t.size), lo, hi)*np.sin(np.pi*t/d)**2*.4
def inhale(): t = T(.42); return bp(noise(t.size), 900, 5200)*(t/.42)**1.6*np.clip((.42-t)/.02, 0, 1)*.42
def cricket(d): 
    t = T(d); g = (np.sin(2*np.pi*3.1*t) > .1)*(.5+.5*np.sin(2*np.pi*46*t)); return np.convolve(np.sin(2*np.pi*4350*t)*g, np.ones(8)/8, "same")*.05
def pat(): t = T(.09); return (bp(noise(t.size), 250, 2600)*np.exp(-t*55)*.6+np.sin(2*np.pi*130*t)*np.exp(-t*50)*.4)
def step(): t = T(1.1); return (sweep(34+70*np.exp(-t*16))*np.exp(-t*3.6)*.85+bp(noise(t.size), 40, 260)*np.exp(-t*6)*.8)
def braam(): 
    t = T(2.4); x = sum(signal.sawtooth(2*np.pi*f*t+f)*g for f, g in [(49, .5), (49.4, .5), (98.3, .35), (146.4, .25), (196, .14)]); return lp(x, 850)*np.minimum(t/.10, 1)*np.exp(-np.maximum(t-.15, 0)*1.5)*.5+step()[0]*0
def shing(): t = T(1.3); return sum(np.sin(2*np.pi*f*t)*g for f, g in [(1760, .25), (2637, .22), (3520, .14), (5274, .08)])*np.exp(-t*4.2)*np.minimum(t/.01, 1)*.7
def slide(d=.95): t = T(d); return sweep(1500*np.exp(-t*1.75)+24*np.sin(2*np.pi*7*t))*np.minimum(t/.02, 1)*np.clip((d-t)/.05, 0, 1)*.26
def boom():
    t = T(2.6); x = sweep(36+130*np.exp(-t*10))*np.exp(-t*1.9)*1.1+bp(noise(t.size), 38, 380)*np.exp(-t*2.6)*1.2+bp(noise(t.size), 600, 7000)*np.exp(-t*15)*.6
    for a in (.35, .55, .72, .95, 1.2): i = int(a*SR); q = T(.25); x[i:i+q.size] += bp(noise(q.size), 500, 3500)*np.exp(-q*26)*.28
    return x*np.clip((2.6-t)/.4, 0, 1)
def coin(k=5):
    x = np.zeros(int(1.1*SR)); 
    for i in range(k): t = T(.32); s = int((.06*i+.02*rng.random())*SR); f = 3100+700*rng.random(); x[s:s+t.size] += (np.sin(2*np.pi*f*t)+.6*np.sin(2*np.pi*f*1.52*t))*np.exp(-t*18)*.13
    return x
def squeak(): t = T(.42); return sweep(900+500*np.sin(2*np.pi*5*t)*np.exp(-t*3))*np.exp(-t*6)*.25
def snore(): t = T(.95); return bp(noise(t.size), 90, 420)*(.5+.5*np.sin(2*np.pi*26*t))*np.sin(np.pi*t/.95)**2*.55
def creak(): t = T(.35); return bp(signal.sawtooth(2*np.pi*np.cumsum(70+60*t)/SR), 400, 1800)*np.sin(np.pi*t/.35)*.35
sfx = np.zeros((N, 2)); dlg = np.zeros((N, 2))
def put(buf, x, t, g=1., pan=0., wrap=False):
    i = int(t*SR); n = min(len(x), N-i)
    if n <= 0: return
    buf[i:i+n, 0] += x[:n]*g*math.sqrt((1-pan)); buf[i:i+n, 1] += x[:n]*g*math.sqrt((1+pan))
b = B
put(sfx, peluit(.40), b["prit0"], .95); put(sfx, boing(), b["pop0"], .8, -.15); put(sfx, snore(), S["L01"][1]-.05, .55, .2)
put(sfx, chime(), b["chime"], .8, .1)
for i in range(4): put(sfx, pat(), b["T1"]+.35+i*.33, .16)
put(sfx, peluit(.34), b["prit1"], .9, -.2); put(sfx, boing(200, 640), b["prit1"]+.02, .8, -.2); put(sfx, whoosh(.3), b["T1c"]-.1, .5)
put(sfx, motor(b["sil1_s"]-b["T2"]-.05), b["T2"], .85); put(sfx, clang(), b["popA"], .85, -.25); put(sfx, boing(180, 560), b["popA"]+.02, .7, -.25); put(sfx, peluit(.16, 3100), b["popA"]+.1, .5, -.25)
put(sfx, whoosh(.35), b["popB"]-.12, .8, .3); put(sfx, boing(240, 760), b["popB"], .75, .3); put(sfx, inhale(), b["sil1_s"]+.04, 1.0)
put(sfx, cricket(1.0), b["sil1_s"]+.5, .5); put(sfx, squeak(), b["sil1_s"]+1.12, .45)
put(sfx, braam(), b["T3"], 1.0); [put(sfx, step(), b["T3"]+x, .85) for x in (0, .62, 1.24)]; put(sfx, peluit(.55, 1500, 24, True), b["T3"]+1.0, .7)
put(sfx, squeak(), b["T3b"]+.12, .9, -.4); put(sfx, whoosh(.6, 200, 1500), b["T3b"]+.35, .7, -.4); put(sfx, step(), b["T3c"], .7)
put(sfx, cricket(b["eye"]-b["sil2_s"]), b["sil2_s"], .6); put(sfx, shing(), b["eye"], .55); put(sfx, cricket(b["T4d"]-b["T4b"]), b["T4b"], .5)
for i in range(8): put(sfx, pat(), b["T4b"]+.18+i*.15, .75, .35*(-1)**i)
put(sfx, creak(), b["T5"]+.05, .6); put(sfx, peluit(.62, 3000), b["prit2"], 1.0); [put(sfx, step(), b["prit2"]+.7+i*.62, .75) for i in range(5) if b["prit2"]+.7+i*.62 < b["sil3_s"]-.35]
put(sfx, creak(), b["sil3_s"]+.25, .4); put(sfx, slide(), b["fall"], .9); put(sfx, boom(), b["boom"], 1.15); put(sfx, coin(9), b["boom"]+.42, .8)
put(sfx, creak(), b["T6"]+.1, .3); put(sfx, whoosh(.25, 300, 1500), b["T6"]+.3, .3); put(sfx, coin(2), S["L15"][1]-.1, .5); put(sfx, whoosh(.4), b["end"]-.45, .4)
# ---------- koplo 132 BPM
def koplo(t0, t1, mode):
    n = int((t1-t0)*SR); x = np.zeros((n, 2)); st = 60/132/4; k = 0
    K = "D.t.DDt.D.tkDkt." ; bass = [0, None, 0, None, 7, None, 0, None, 5, None, 5, None, 7, None, 3, None]
    lead = [12, None, 15, 14, 12, None, 10, None, 12, 14, 15, None, 19, 17, 15, 14, 12, None, 10, 12, 8, None, 7, None, 8, 10, 12, None, 7, None, None, None]
    root = 55*2**(0/12) if mode != "boss" else 55*2**(-2/12)
    def add(s, i, g, p=0.): m = min(len(s), n-i); x[i:i+m, 0] += s[:m]*g*math.sqrt(1-p); x[i:i+m, 1] += s[:m]*g*math.sqrt(1+p)
    while k*st < t1-t0-.03:
        i = int(k*st*SR); c = K[k % 16]
        if c == "D": q = T(.24); add(sweep(72+95*np.exp(-q*30))*np.exp(-q*11), i, .50, -.05)
        if c == "t": q = T(.12); add(bp(noise(q.size), 900, 5200)*np.exp(-q*42)*.6+sweep(410+120*np.exp(-q*50))*np.exp(-q*30)*.5, i, .34, .18)
        if c == "k": q = T(.16); add(sweep(210+170*(q/.16))*np.exp(-q*16), i, .30, -.2)
        if k % 2 == 0 and mode != "calm": q = T(.05); add(bp(noise(q.size), 6500, 13000)*np.exp(-q*(70 if k % 4 else 30)), i, .16, .25)
        if bass[k % 16] is not None: q = T(st*1.9); f = root*2**(bass[k % 16]/12); add(np.tanh(1.4*(np.sin(2*np.pi*f*q)+.35*np.sin(4*np.pi*f*q)))*np.minimum(q/.006, 1)*np.exp(-q*5), i, .30)
        L = lead[(k//1) % 32]
        if L is not None and mode in ("street", "win", "calm"):
            q = T(st*2.1); f = 220*2**(L/12)*(1+.008*np.sin(2*np.pi*6.2*q)*np.minimum(q/.1, 1))*(1-.05*np.exp(-q*45)); add((sweep(f)+.3*sweep(2*f)+.12*sweep(3*f))*np.minimum(q/.012, 1)*np.exp(-q*6), i, .13 if mode != "calm" else .09, .1)
        k += 1
    f = int(.05*SR); x[-f:] *= np.linspace(1, 0, f)[:, None]; return x
mus = np.zeros((N, 2))
for a, z, m, g in [(b["pop0"]+.4, S["L01"][1]+.05, "street", .55), (b["T1"], b["sil1_s"], "street", 1.), (b["T3"]+.05, b["sil2_s"], "boss", .95), (b["prit2"]+.6, b["sil3_s"], "win", 1.05), (b["T6"], S["L15"][0]-.05, "calm", .7)]:
    k = koplo(a, z, m); i = int(a*SR); mus[i:i+len(k)] += k[:N-i]*g
for i, (s, e) in S.items(): put(dlg, V[i]["y"], s, 1.0, C["voices"][V[i]["l"]["speaker"]]["pan"])
env = np.abs(dlg).sum(1); k = np.ones(int(.09*SR))/int(.09*SR); m = signal.fftconvolve((signal.fftconvolve(env, k, "same") > .012).astype(float), k, "same").clip(0, 1)[:, None]
mid = signal.sosfilt(signal.butter(2, [900, 4200], "bandpass", fs=SR, output="sos"), mus, axis=0)
mix = dlg*1.18 + (mus-.55*mid*m)*(1-.45*m)*.62 + sfx*(1-.22*m)*.95
amb = np.stack([lp(noise(N), 500), lp(noise(N), 500)], 1)*.0035; mix += amb   # room tone: hening tidak pernah digital-nol
mix = signal.sosfilt(signal.butter(2, 30, "highpass", fs=SR, output="sos"), mix, axis=0)
def lufs(x):
    sf.write(str(A/"_t.wav"), x, SR, subtype="FLOAT"); r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(A/"_t.wav"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    (A/"_t.wav").unlink(); s = r[r.rfind("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+)", s)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])
def limit(x, ceil_db):
    c = 10**(ceil_db/20); up = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1); pk = up[:len(x)*4].reshape(-1, 4).max(1); g = np.minimum(1, c/np.maximum(pk, 1e-9))
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    w = int(.005*SR); g = minimum_filter1d(g, 2*w+1); g = uniform_filter1d(g, 2*w+1)
    rel = signal.lfilter([1-.9994], [1, -.9994], (1-g)[::1]); g = np.minimum(g, 1-rel*.9); return x*g[:, None]
CEIL = -3.0; gain = 1.
for _ in range(5):
    y = limit(mix*gain, CEIL); I, P = lufs(y); gain *= 10**((-15-I)/20)
    if abs(I+15) < .1: break
sf.write(str(A/"Asep_Ep2_master.wav"), y, SR, subtype="PCM_24"); print(f"MASTER {end:.2f}s {NF}f  I={I} LUFS TP={P} dBTP")
for n, x in (("dialog", dlg), ("sfx", sfx), ("musik", mus)): sf.write(str(A/"stems"/f"{n}.wav"), x*.7, SR, subtype="PCM_16")
# ---------- lipsync 24fps + timeline
spk = ["tp", "tp2", "tp3", "bos", "dedi", "asep"]; cur = {s: np.zeros(NF) for s in spk}; h = SR//FPS
for i, (s, e) in S.items():
    y0 = V[i]["y"][:int(V[i]["d"]*SR)]; f0 = s*FPS
    for f in range(int(s*FPS), min(NF, int(e*FPS)+1)): j = int((f/FPS-s)*SR); seg = y0[max(0, j):max(0, j+h)]; cur[V[i]["l"]["speaker"]][f] = max(cur[V[i]["l"]["speaker"]][f], np.sqrt((seg**2).mean()) if seg.size else 0)
for s in spk: v = cur[s]; p = np.percentile(v[v > .01], 90); cur[s] = np.clip((v-.012)/p, 0, 1)
with open(A/"lipsync_ep2.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["frame"]+spk); [w.writerow([i]+[f"{cur[s][i]:.4f}" for s in spk]) for i in range(NF)]
tl = dict(title=C["title"], fps=FPS, total_frames=NF, total_duration=end, beats=B, lines=[dict(id=i, speaker=V[i]["l"]["speaker"], style=V[i]["l"]["style"], start=round(s, 3), end=round(e, 3), sub=V[i]["l"]["sub"], tts_text=V[i]["l"]["tts"]) for i, (s, e) in S.items()])
(A/"timeline_ep2.json").write_text(json.dumps(tl, indent=1, ensure_ascii=False)); print(json.dumps(B)); print({k: (round(a, 2), round(z, 2)) for k, (a, z) in S.items()})
