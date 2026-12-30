"""Pilihan take -> timeline nyata (jeda naskah) -> SFX/ambien/musik sintetis orisinal -> master -15 LUFS. Keluar: master, timeline_p01.json, lipsync_p01.csv, shots_manifest.json"""
import csv, json, math, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d
A = Path(__file__).resolve().parent; PART = A.parent; SR = 48000; FPS = 24; LN = json.loads((A/"lines_p01.json").read_text()); SC = json.loads((A/"takes/scores.json").read_text())
PICK = json.loads((A/"picks.json").read_text()); C = json.loads((PART.parent/"P01_shots_and_beats_contract.json").read_text()); rng = np.random.default_rng(417)
def flt(x, f, k, o=2): return signal.sosfilt(signal.butter(o, f, k, fs=SR, output="sos"), x)
bp = lambda x, a, b: flt(x, [a, b], "bandpass"); lp = lambda x, f, o=2: flt(x, f, "lowpass", o); hp = lambda x, f, o=2: flt(x, f, "highpass", o)
T = lambda d: np.arange(int(d*SR))/SR; noise = lambda n: rng.normal(0, 1, n); sweep = lambda f: np.sin(2*np.pi*np.cumsum(f)/SR)
def verb(x, d=1.2, wet=.3, fc=3000, dec=4., seed=1):
    r = np.random.default_rng(seed); t = T(d); ir = lp(r.normal(0, 1, t.size), fc)*np.exp(-t*dec); ir /= np.sqrt((ir**2).sum()); c = signal.fftconvolve(x, ir); return np.pad(x, (0, c.size-x.size))*(1-wet*.4)+c*wet
# ---------- vokal: rapikan jeda dalam (hanya potong hening), kompresi lembut
MAXGAP = .30
def tighten(w, words):
    r = np.sqrt(np.convolve(w**2, np.ones(960)/960, "same")); q = (r < r.max()*.012).astype(int); e = np.flatnonzero(np.diff(np.r_[0, q, 0])); out = []; p = 0; cuts = []
    for a, b in zip(e[::2], e[1::2]):
        if a < .15*SR or b > len(w)-.15*SR or (b-a)/SR <= MAXGAP: continue
        k = int(MAXGAP/2*SR); s, z = a+k, b-k; out.append(w[p:s]); p = z; cuts.append((s/SR, z/SR))
    out.append(w[p:]); y = out[0].copy(); f = 480
    for o in out[1:]: o = o.copy(); y[-f:] = y[-f:]*np.linspace(1, 0, f)+o[:f]*np.linspace(0, 1, f); y = np.concatenate([y, o[f:]])
    def mv(t):
        d = 0
        for s, z in cuts: d += min(max(0, t-s), z-s)+(f/SR if t > z else 0)
        return t-d
    return y, [dict(word=x["word"], s=round(mv(max(0, x["s"])), 3), e=round(mv(x["e"]), 3)) for x in words]
def comp(x, th=.2, r=2.2): e = np.sqrt(np.convolve(x**2, np.ones(720)/720, "same")+1e-12); return x*np.where(e > th, (th+(e-th)/r)/np.maximum(e, 1e-9), 1)
def dsp(x, who):
    x = hp(x-x.mean(), 65); x = x/np.sqrt((x[np.abs(x) > .01]**2).mean())*.165; x = comp(x+(.10*lp(x, 170) if who == "narator" else 0))
    if who in ("aris", "bagas"): x = verb(x, .55, .16, 3200, 9, 3)
    if who == "damar": x = x+.18*lp(x, 200)+.10*bp(x, 2500, 6000)
    x *= .165/np.sqrt((x[np.abs(x) > .01]**2).mean()); return x*min(1, .92/abs(x).max())
V = {}
for l in LN:
    t = next(r for r in SC[l["id"]] if r["take"].endswith(f"_s{PICK[l['id']]}")); w, _ = sf.read(str(A/"takes"/f"{t['take']}.wav")); y, ws = tighten(w, t["words"]); d = len(y)/SR; z = dsp(y, l["speaker"]); sf.write(str(A/"clips"/f"{l['id']}.wav"), z[:len(y)], SR, subtype="PCM_24"); V[l["id"]] = dict(y=z, d=d, ws=ws, l=l)
# ---------- timeline: jeda naskah = hening nyata; bantalan napas 115 ms ikut dihitung
S = {}; t = .16; PAD = .15
for l in LN: i = l["id"]; S[i] = (t, t+V[i]["d"]); t = S[i][1]+l["pause_after_sec"]-PAD+(.12 if i in ("L09", "L13") else 0)+(.10 if i in ("L02", "L06") else 0)
def wt(i, w, k=0, end=False): m = [x for x in V[i]["ws"] if re.sub(r"\W", "", x["word"].lower()).startswith(w)]; return S[i][0]+m[k]["e" if end else "s"]
B = dict(dorong=S["L01"][0]+.35, potongDamar=wt("L02", "padahal")-.06, kering=wt("L02", "kering"), jeda=S["L02"][1]-.02, rew=S["L03"][0]+.62, potongOTS=wt("L04", "damar")-.05, server=wt("L05", "faktur"), kode=wt("L06", "terdaftar")-.08, pintu=S["L06"][1]+.02, potongLampu=wt("L07", "damar")-.10, klik=wt("L07", "mematikan", end=True)-.18,
    vak1=S["L09"][1]-.06, vak1e=S["L10"][0], langkah=S["L10"][0]+.10, terang=wt("L10", "lampu"), potongMata=wt("L11", "sepupu")+1.05, potongBagas=S["L12"][0]-.10, vak2=S["L13"][1]-.06, vak2e=S["L14"][0]+.0, lepas=S["L14"][0]+.15, potongMeja=wt("L14", "dan", 1)-.06, foto=wt("L15", "yang")-.05, tamat=S["L16"][0]+.05)
ST = [0]+[S[i][0]-.12 for i in ("L02", "L04", "L06", "L08", "L10", "L13", "L15")]; ST = [int(round(x*FPS))+1 for x in ST]; NF = int(math.ceil((S["L16"][1]+.62)*FPS)); END = NF/FPS; N = int(round(END*SR)); B = {k: round(v, 3) for k, v in B.items()}
shots = [dict(id=q["id"], start_frame=a, end_frame=(ST[k+1]-1 if k < 7 else NF), lines=q["lines"], micro_header=q["micro_header"], kontrak=[q["start_frame"], q["end_frame"]]) for k, (q, a) in enumerate(zip(C["shots"], ST))]
b = B; sh = {q["id"]: (q["start_frame"]-1)/FPS for q in shots}
# ---------- SFX
def click(f=2200, d=.05): t = T(d); return bp(noise(t.size), f*.5, f*2)*np.exp(-t*160)*.9+np.sin(2*np.pi*180*t)*np.exp(-t*90)*.5
def vhs(): t = T(.42); x = np.zeros(t.size); c = click(1500, .09); x[:c.size] += c; k = int(.10*SR); d = click(900, .12); x[k:k+d.size] += d*.8; return x+np.sin(2*np.pi*15734/4*t)*np.exp(-t*4)*.012+bp(noise(t.size), 60, 240)*np.exp(-t*12)*.6
def rewind(d): 
    t = T(d); u = t/d; f = 420+1500*u**1.4; x = sweep(f*(1+.25*signal.sawtooth(2*np.pi*(11+16*u)*t)))*.16+bp(noise(t.size), 700, 5200)*(.35+.65*(signal.sawtooth(2*np.pi*(13+18*u)*t) > 0))*.24; return (x+lp(noise(t.size), 420)*.25*u)*np.minimum(t/.06, 1)*np.clip((d-t)/.07, 0, 1)
def whoosh(d=.5, a=250, z=2600): t = T(d); return bp(noise(t.size), a, z)*np.sin(np.pi*(t/d)**1.4)**2*.5
def unlock(): 
    x = np.zeros(int(1.5*SR))
    for a, f, g in ((0, 1300, .8), (.09, 700, 1.), (.17, 480, .9)): c = click(f, .12)*g; i = int(a*SR); x[i:i+c.size] += c
    t = T(1.0); i = int(.24*SR); x[i:i+t.size] += bp(signal.sawtooth(2*np.pi*np.cumsum(58+34*np.sin(2*np.pi*1.1*t))/SR), 240, 1500)*np.sin(np.pi*t/1.)**2*.13+lp(noise(t.size), 180)*np.exp(-t*7)*1.1; return verb(x, .9, .35, 2600, 6, 5)
def step(wet=True): t = T(.22); return lp(noise(t.size), 260)*np.exp(-t*38)*1.7+np.sin(2*np.pi*78*t)*np.exp(-t*34)*.5+(bp(noise(t.size), 1800, 6000)*np.exp(-((t-.03)/.022)**2)*.20 if wet else 0)
def paper(d=.6): t = T(d); return bp(noise(t.size), 1200, 7500)*(np.sin(np.pi*t/d)**2)*(.6+.4*np.convolve(noise(t.size), np.ones(900)/30, "same").clip(-1, 1))*.16
def pen(d=1.3): t = T(d); return bp(noise(t.size), 2600, 8200)*np.abs(np.sin(2*np.pi*3.1*t+1.5*np.sin(2*np.pi*1.3*t)))**1.4*.13*np.minimum(t/.05, 1)*np.clip((d-t)/.08, 0, 1)
def thud(g=1.): t = T(2.2); return (sweep(38+58*np.exp(-t*18))*np.exp(-t*2.3)+lp(noise(t.size), 120)*np.exp(-t*9)*.8)*g
def beat(): t = T(.42); return sweep(46+34*np.exp(-t*30))*np.exp(-t*13)*np.minimum(t/.006, 1)
def thunder(d=3.4): t = T(d); return lp(noise(t.size), 170)*(np.exp(-t*1.2)*np.minimum(t/.25, 1))*(1+.6*np.sin(2*np.pi*2.3*t+np.sin(5*t)))*1.3
def squeal(): t = T(.5); return bp(signal.sawtooth(2*np.pi*np.cumsum(300+80*t)/SR), 900, 3200)*np.sin(np.pi*t/.5)**2*.05
def shutter(): x = np.zeros(int(.16*SR)); c = click(3600, .05); x[:c.size] += c*.5; i = int(.07*SR); x[i:i+c.size] += c*.35; return x
sfx = np.zeros((N, 2)); dlg = np.zeros((N, 2)); mus = np.zeros((N, 2))
def put(buf, x, t, g=1., pan=0.):
    i = max(0, int(t*SR)); n = min(len(x), N-i)
    if n > 0: buf[i:i+n, 0] += x[:n]*g*math.sqrt(1-pan); buf[i:i+n, 1] += x[:n]*g*math.sqrt(1+pan)
put(sfx, thunder(), 0, .32, -.2); put(sfx, thud(), 0.02, .55); put(sfx, paper(.9), b["dorong"], .9, -.1); put(sfx, pen(1.5), S["L02"][0]+.25, .9, .1); put(sfx, whoosh(.4), b["potongDamar"]-.18, .35)
put(sfx, vhs(), b["jeda"], .95); put(sfx, rewind(sh["Sh03"]-b["rew"]+.02), b["rew"], .62); put(sfx, click(900, .1), sh["Sh03"]-.01, .8)
for i in range(5): put(sfx, click(2600+300*(i % 3), .04), b["potongOTS"]+.6+i*.21+.05*rng.random(), .10, .2)
put(sfx, click(3000, .05), b["server"], .16); put(sfx, paper(.45), b["kode"], .8, .15); put(sfx, unlock(), b["pintu"], .95, .3); put(sfx, whoosh(.35), b["pintu"]+.16, .4)
for i in range(4): put(sfx, verb(step(), .5, .3, 2200, 8, 6), b["pintu"]+.72+i*.46, .50+.06*i, .35-.08*i)
put(sfx, click(1700, .08), b["klik"], 1.0, .15); put(sfx, lp(thud(.5), 90), b["klik"]+.02, .5); put(sfx, paper(.5), S["L08"][0]+1.2, .45, .1)
for i in range(3): put(sfx, verb(step(False), .5, .25, 2200, 8, 7), b["langkah"]+.12+i*.42, .55, .3-.12*i)
put(sfx, thud(), b["terang"], .72); put(sfx, bp(noise(int(1.2*SR)), 400, 3000)*np.exp(-T(1.2)*5)*.10, b["terang"], 1); put(sfx, whoosh(.45), b["terang"]-.42, .45)
for i in range(int((S["L13"][1]-S["L13"][0])/.86)): 
    for j, g in ((0, .62), (.26, .40)): put(sfx, beat(), S["L13"][0]+.2+i*.86+j, g)
put(sfx, squeal(), S["L13"][0]+.9, .5, .1); put(sfx, squeal()[::-1].copy(), b["lepas"]+.25, .22, .1); put(sfx, shutter(), b["foto"], .55, .1); put(sfx, thud(), S["L15"][1]-.10, .95); put(sfx, thunder(3.), b["tamat"]-.2, .30, .25)
# ---------- ambien hujan (dalam ruangan) + dengung
br = lp(noise(N), 900, 1); hi = bp(noise(N), 2500, 9000); mod = 1+.18*np.sin(2*np.pi*.07*np.arange(N)/SR); amb = np.stack([(br*.030+hi*.0042)*mod, (np.roll(br, 9111)*.030+np.roll(hi, 7001)*.0042)*mod], 1)
for _ in range(int(END*5)): d = T(.05); f = rng.uniform(900, 3400); put(amb, np.sin(2*np.pi*f*d)*np.exp(-d*110), rng.uniform(0, END-.1), rng.uniform(.004, .016), rng.uniform(-.8, .8))
tt = np.arange(N)/SR; amb += (np.sin(2*np.pi*50*tt)*.0022+np.sin(2*np.pi*100*tt)*.0014)[:, None]
g = np.ones(N); i0, i1 = int(b["jeda"]*SR), int(sh["Sh03"]*SR); g[i0:i1] = .12
# ---------- musik: dengung D minor + ostinato petik 84 BPM + nada piano jarang; intensitas ikut babak
def seg(a, z, inten):
    n = int((z-a)*SR); t = np.arange(n)/SR; x = np.zeros((n, 2)); r = 36.71*2
    for k, (f, gg) in enumerate(((r, .30), (r*1.003, .24), (r*1.5, .13*inten), (r*2.003, .12), (r*2.378, .09*inten))): o = lp(signal.sawtooth(2*np.pi*f*t+k), 170+260*inten)*gg*(1+.15*np.sin(2*np.pi*.13*t+k)); x[:, k % 2] += o; x[:, 1-k % 2] += o*.6
    st = 60/84/2; O = [0, 7, 12, 7, 3, 7, 10, 7, 0, 7, 12, 7, 1, 7, 8, 7]; k0 = int(round(a/st))
    for k in range(int((z-a)/st)):
        q = T(.5); f = 146.83*2**(O[(k0+k) % 16]/12); p = (np.sin(2*np.pi*f*q)+.4*np.sin(4*np.pi*f*q)*np.exp(-q*6))*np.exp(-q*(9-3*inten))*np.minimum(q/.004, 1)*(.05+.08*inten)*(1.25 if (k0+k) % 4 == 0 else .9); i = int(k*st*SR); m = min(len(p), n-i); pn = .35*(-1)**k; x[i:i+m, 0] += p[:m]*math.sqrt(1-pn); x[i:i+m, 1] += p[:m]*math.sqrt(1+pn)
        if inten > .55: q = T(.05); h = bp(noise(q.size), 5000, 11000)*np.exp(-q*95)*.05*inten; m = min(len(h), n-i); x[i:i+m] += h[:m, None]
        if (k0+k) % 16 == 0: q = T(2.6); f = 293.66*2**([0, 3, -2, 1][((k0+k)//16) % 4]/12); p = sum(np.sin(2*np.pi*f*h*q)*gg*np.exp(-q*(1.6+h)) for h, gg in ((1, .5), (2, .22), (3, .1), (4.02, .05)))*np.minimum(q/.003, 1)*.20; m = min(len(p), n-i); x[i:i+m] += p[:m, None]
    f = int(.04*SR); x[:f] *= np.linspace(0, 1, f)[:, None]; e = int(.15*SR); x[-e:] *= np.linspace(1, 0, e)[:, None]; return x
for a, z, inten, gg in ((0, S["L02"][0]+1.8, .45, .9), (S["L02"][0]+1.8, b["jeda"], .75, 1.), (sh["Sh03"], sh["Sh04"], .30, .85), (sh["Sh04"], b["pintu"], .6, .95), (b["pintu"]+.25, sh["Sh05"], .35, .8), (sh["Sh05"], b["vak1"], .55, .8), (b["terang"], b["potongBagas"], .95, 1.05), (b["potongBagas"], sh["Sh07"], .45, .75), (sh["Sh07"], b["vak2"], .8, .9), (b["lepas"]+.6, sh["Sh08"], .4, .8), (sh["Sh08"], S["L15"][1]-.1, .25, .6), (S["L15"][1]+.1, END, .75, .85)):
    x = seg(a, z, inten)*gg; i = int(a*SR); m = min(len(x), N-i); mus[i:i+m] += x[:m]
for a, z in ((b["vak1"], b["vak1e"]), (b["vak2"], b["vak2e"])): i, j = int(a*SR), int(z*SR); g[i:j] = np.minimum(g[i:j], .10); mus[i+int(.15*SR):j] = 0
g = uniform_filter1d(g, int(.06*SR)); amb *= g[:, None]; PAN = dict(narator=0, damar=0, aris=-.10, bagas=.14)
for i, (s, e) in S.items(): put(dlg, V[i]["y"], s, 1., PAN[V[i]["l"]["speaker"]])
env = np.abs(dlg).sum(1); k = np.ones(int(.09*SR))/int(.09*SR); m = signal.fftconvolve((signal.fftconvolve(env, k, "same") > .012).astype(float), k, "same").clip(0, 1)[:, None]; mid = signal.sosfilt(signal.butter(2, [700, 4200], "bandpass", fs=SR, output="sos"), mus, axis=0)
mix = dlg*1.2+(mus-.5*mid*m)*(1-.42*m)*.70+sfx*(1-.18*m)*.62+amb*.95; mix = signal.sosfilt(signal.butter(2, 28, "highpass", fs=SR, output="sos"), mix, axis=0); f = int(.35*SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
def lufs(x):
    p = A/"_t.wav"; sf.write(str(p), x, SR, subtype="FLOAT"); r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; p.unlink(); s = r[r.rfind("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+)", s)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])
def limit(x, db):
    c = 10**(db/20); pk = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1)[:len(x)*4].reshape(-1, 4).max(1); q = np.minimum(1, c/np.maximum(pk, 1e-9)); w = int(.005*SR); q = uniform_filter1d(minimum_filter1d(q, 2*w+1), 2*w+1); q = np.minimum(q, 1-signal.lfilter([1-.9994], [1, -.9994], 1-q)*.9); return x*q[:, None]
gain = 1.
for _ in range(6):
    y = limit(mix*gain, -3.0); I, P = lufs(y); gain *= 10**((-15-I)/20)
    if abs(I+15) < .06: break
sf.write(str(A/"SB01_P01_master.wav"), y, SR, subtype="PCM_24"); [sf.write(str(A/"stems"/f"{n}.wav"), x*.7, SR, subtype="PCM_16") for n, x in (("dialog", dlg), ("sfx", sfx), ("musik", mus), ("ambien", amb))]
db = lambda x: round(20*math.log10(np.sqrt((x**2).mean())+1e-9), 1); vk = {n: db(y[int((b[n]+.16)*SR):int((b[n+"e"]-.02)*SR)]) for n in ("vak1", "vak2")}; md = {i: round(db(dlg[int(s*SR):int(e*SR)]*1.2)-db(((mus-.5*mid*m)*(1-.42*m)*.70+sfx*(1-.18*m)*.62+amb*.95)[int(s*SR):int(e*SR)]), 1) for i, (s, e) in S.items()}
print(f"MASTER {END:.2f}s {NF}f I={I} TP={P} | hening {vk} | dialog di atas latar (dB) {md}")
# ---------- lipsync 24 fps: hanya L08/L09 (aris) & L12 (bagas)
cur = {w: np.zeros(NF+1) for w in ("damar", "aris", "bagas")}; h = SR//FPS
for i in ("L08", "L09", "L12"):
    s, e = S[i]; y0 = V[i]["y"][:int(V[i]["d"]*SR)]; v = cur[V[i]["l"]["speaker"]]
    for f in range(int(s*FPS)+1, min(NF, int(e*FPS)+1)+1): j = int(((f-1)/FPS-s)*SR); q = y0[max(0, j):max(0, j+h)]; v[f] = np.sqrt((q**2).mean()) if q.size else 0
for w in ("aris", "bagas"): v = cur[w]; p = np.percentile(v[v > .01], 90); cur[w] = np.clip((v-.014)/p, 0, 1)
with open(A/"lipsync_p01.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["frame", "damar", "aris", "bagas"]); [w.writerow([i]+[f"{cur[k][i]:.4f}" for k in ("damar", "aris", "bagas")]) for i in range(1, NF+1)]
hd = []
for q in shots:
    a, z = (q["start_frame"]-1)/FPS, q["end_frame"]/FPS; sw = {"Sh02": (b["jeda"], "<< MUNDUR 48 JAM"), "Sh08": (b["tamat"], "BERSAMBUNG")}.get(q["id"]); hd += [dict(text=q["micro_header"], start=round(a, 3), end=round(sw[0] if sw else z, 3))]+([dict(text=sw[1], start=round(sw[0], 3), end=round(z, 3))] if sw else [])
(A/"timeline_p01.json").write_text(json.dumps(dict(title=C["episode"], fps=FPS, total_frames=NF, total_duration=END, beats=b, headers=hd, shots=shots, lines=[dict(id=i, speaker=V[i]["l"]["speaker"], start=round(s, 3), end=round(e, 3), tts_text=V[i]["l"]["tts_text"], sub_id=V[i]["l"]["sub_id"], sub_en=V[i]["l"]["sub_en"], words=[dict(word=x["word"], start=round(s+x["s"], 3), end=round(s+x["e"], 3)) for x in V[i]["ws"]]) for i, (s, e) in S.items()]), indent=1, ensure_ascii=False))
(PART/"Blender/shots_manifest.json").write_text(json.dumps(dict(episode=C["episode"], fps=FPS, width=1080, height=1920, shots=[dict(id=q["id"], script=f"shots/render_{q['id'].lower()}.py", start_frame=q["start_frame"], end_frame=q["end_frame"], hash_inputs=["sb01_core.py", "sb01_set.py", "../Audio/lipsync_p01.csv", "../Audio/timeline_p01.json"]) for q in shots]), indent=1))
print(json.dumps(b)); [print(q["id"], q["start_frame"], q["end_frame"], f"{(q['end_frame']-q['start_frame']+1)/FPS:.1f}s", "kontrak", q["kontrak"]) for q in shots]
