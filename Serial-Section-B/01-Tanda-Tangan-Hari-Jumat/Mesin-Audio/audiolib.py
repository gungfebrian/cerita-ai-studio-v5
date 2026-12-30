"""Mesin audio SB01 bersama (Part 02+): vokal, SFX/ambien/musik sintetis orisinal, master -15 LUFS, timeline, lipsync, manifest."""
import csv, json, math, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d
SB = Path(__file__).resolve().parents[1]; SR = 48000; FPS = 24; rng = np.random.default_rng(417)
def flt(x, f, k, o=2): return signal.sosfilt(signal.butter(o, f, k, fs=SR, output="sos"), x)
bp = lambda x, a, b: flt(x, [a, b], "bandpass"); lp = lambda x, f, o=2: flt(x, f, "lowpass", o); hp = lambda x, f, o=2: flt(x, f, "highpass", o)
T = lambda d: np.arange(int(d*SR))/SR; noise = lambda n: rng.normal(0, 1, n); sweep = lambda f: np.sin(2*np.pi*np.cumsum(f)/SR)
def verb(x, d=1.2, wet=.3, fc=3000, dec=4., seed=1):
    r = np.random.default_rng(seed); t = T(d); ir = lp(r.normal(0, 1, t.size), fc)*np.exp(-t*dec); ir /= np.sqrt((ir**2).sum()); c = signal.fftconvolve(x, ir); return np.pad(x, (0, c.size-x.size))*(1-wet*.4)+c*wet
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
def dsp(x, who, room=None):
    x = hp(x-x.mean(), 65); x = x/np.sqrt((x[np.abs(x) > .01]**2).mean())*.165; x = comp(x+(.10*lp(x, 170) if who == "narator" else 0))
    if who != "narator" and room: x = verb(x, *room)
    x *= .165/np.sqrt((x[np.abs(x) > .01]**2).mean()); return x*min(1, .92/abs(x).max())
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
def clink(f=2900, d=.5): t = T(d); return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(9+6*i))*g for i, (k, g) in enumerate(((1, .5), (2.76, .3), (5.4, .16))))
def keytap(): t = T(.045); return bp(noise(t.size), 1500, 5200)*np.exp(-t*190)*.6+np.sin(2*np.pi*520*t)*np.exp(-t*130)*.25
def notif(): t = T(.5); return sum(np.where(t > o, np.sin(2*np.pi*f*(t-o))*np.exp(-np.maximum(t-o, 0)*9), 0)*.3 for f, o in ((880, 0), (1318, .11)))
def buzz(d=.55, f=165): t = T(d); return lp(signal.square(2*np.pi*f*t), 900)*np.minimum(t/.02, 1)*np.clip((d-t)/.03, 0, 1)*.22+bp(noise(t.size), 200, 900)*.05
def clank(f=640): t = T(.7); return sum(np.sin(2*np.pi*f*k*t+k)*np.exp(-t*(7+4*i))*g for i, (k, g) in enumerate(((1, .4), (1.71, .3), (2.93, .25), (4.6, .15))))+np.pad(click(2600, .06), (0, t.size-int(.06*SR)))*.6
def cloth_pat(): t = T(.24); return lp(noise(t.size), 620)*np.exp(-t*30)*1.2+np.sin(2*np.pi*95*t)*np.exp(-t*36)*.6
def printer(d): t = T(d); return (bp(noise(t.size), 500, 3800)*(.35+.65*(signal.sawtooth(2*np.pi*7.5*t) > .1))*.16+np.sin(2*np.pi*(210+40*np.sign(np.sin(2*np.pi*3.7*t)))*t)*.03)*np.minimum(t/.08, 1)*np.clip((d-t)/.1, 0, 1)
def beep(f=1760, d=.09): t = T(d); return np.sin(2*np.pi*f*t)*np.minimum(t/.004, 1)*np.clip((d-t)/.01, 0, 1)*.25
def ringtone(): t = T(1.1); return sum(np.where((t > o) & (t < o+.16), np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t), 0) for f, o in ((988, 0), (1319, .16), (988, .32), (1319, .48)))*.10
def engine(d=2.): t = T(d); return lp(signal.sawtooth(2*np.pi*np.cumsum(46+10*np.sin(2*np.pi*.6*t))/SR), 260)*np.sin(np.pi*t/d)**1.4*.6+lp(noise(t.size), 300)*np.sin(np.pi*t/d)**2*.4
def slam(): t = T(.9); return lp(noise(t.size), 420)*np.exp(-t*16)*1.9+np.sin(2*np.pi*64*t)*np.exp(-t*13)*.9
def chirp(): t = T(.16); return np.sin(2*np.pi*np.cumsum(3300+900*np.sin(2*np.pi*rng.uniform(9, 16)*t)+rng.uniform(-400, 500))/SR)*np.sin(np.pi*t/.16)**2
def seg(a, z, inten):
    n = int((z-a)*SR); t = np.arange(n)/SR; x = np.zeros((n, 2)); r = 36.71*2
    for k, (f, gg) in enumerate(((r, .30), (r*1.003, .24), (r*1.5, .13*inten), (r*2.003, .12), (r*2.378, .09*inten))): o = lp(signal.sawtooth(2*np.pi*f*t+k), 170+260*inten)*gg*(1+.15*np.sin(2*np.pi*.13*t+k)); x[:, k % 2] += o; x[:, 1-k % 2] += o*.6
    st = 60/84/2; O = [0, 7, 12, 7, 3, 7, 10, 7, 0, 7, 12, 7, 1, 7, 8, 7]; k0 = int(round(a/st))
    for k in range(int((z-a)/st)):
        q = T(.5); f = 146.83*2**(O[(k0+k) % 16]/12); p = (np.sin(2*np.pi*f*q)+.4*np.sin(4*np.pi*f*q)*np.exp(-q*6))*np.exp(-q*(9-3*inten))*np.minimum(q/.004, 1)*(.05+.08*inten)*(1.25 if (k0+k) % 4 == 0 else .9); i = int(k*st*SR); m = min(len(p), n-i); pn = .35*(-1)**k; x[i:i+m, 0] += p[:m]*math.sqrt(1-pn); x[i:i+m, 1] += p[:m]*math.sqrt(1+pn)
        if inten > .55: q = T(.05); h = bp(noise(q.size), 5000, 11000)*np.exp(-q*95)*.05*inten; m = min(len(h), n-i); x[i:i+m] += h[:m, None]
        if (k0+k) % 16 == 0: q = T(2.6); f = 293.66*2**([0, 3, -2, 1][((k0+k)//16) % 4]/12); p = sum(np.sin(2*np.pi*f*h*q)*gg*np.exp(-q*(1.6+h)) for h, gg in ((1, .5), (2, .22), (3, .1), (4.02, .05)))*np.minimum(q/.003, 1)*.20; m = min(len(p), n-i); x[i:i+m] += p[:m, None]
    f = int(.04*SR); x[:f] *= np.linspace(0, 1, f)[:, None]; e = int(.15*SR); x[-e:] *= np.linspace(1, 0, e)[:, None]; return x
def lufs(x):
    p = A/"_t.wav"; sf.write(str(p), x, SR, subtype="FLOAT"); r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; p.unlink(); s = r[r.rfind("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+)", s)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1])
def limit(x, db):
    c = 10**(db/20); pk = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(1)[:len(x)*4].reshape(-1, 4).max(1); q = np.minimum(1, c/np.maximum(pk, 1e-9)); w = int(.005*SR); q = uniform_filter1d(minimum_filter1d(q, 2*w+1), 2*w+1); q = np.minimum(q, 1-signal.lfilter([1-.9994], [1, -.9994], 1-q)*.9); return x*q[:, None]
class Mix:
    def __init__(s, part, rooms={}):
        s.part = part; s.PART = SB/f"Part-{part}"; s.A = A = s.PART/"Audio"; globals()["A"] = A; s.LN = json.loads((A/f"lines_p{part}.json").read_text()); SC = json.loads((A/"takes/scores.json").read_text()); PICK = json.loads((A/"picks.json").read_text()); s.C = json.loads((SB/f"P{part}_shots_and_beats_contract.json").read_text()); s.V = {}
        for l in s.LN:
            t = next(r for r in SC[l["id"]] if r["take"].endswith(f"_s{PICK[l['id']]}")); assert t["cov"] >= .85, (l["id"], t["cov"]); w, _ = sf.read(str(A/"takes"/f"{t['take']}.wav")); y, ws = tighten(w, t["words"]); z = dsp(y, l["speaker"], rooms.get(l["id"])); sf.write(str(A/"clips"/f"{l['id']}.wav"), z[:len(y)], SR, subtype="PCM_24"); s.V[l["id"]] = dict(y=z, d=len(y)/SR, ws=ws, l=l, cov=t["cov"])
    def place(s, pause, start=.16, tail=.62, starts=None):
        """pause = {Lxx: jeda setelah baris}. Bantalan napas 115 ms ikut dihitung"""
        s.S = {}; t = start
        for l in s.LN: i = l["id"]; s.S[i] = (t, t+s.V[i]["d"]); t = s.S[i][1]+pause.get(i, .25)-.15
        s.NF = int(math.ceil((s.S[s.LN[-1]["id"]][1]+tail)*FPS)); s.END = s.NF/FPS; s.N = int(round(s.END*SR))
    def wt(s, i, w, k=0, end=False):
        m = [x for x in s.V[i]["ws"] if re.sub(r"\W", "", x["word"].lower()).startswith(w)]; assert len(m) > k, (i, w, [x["word"] for x in s.V[i]["ws"]]); return s.S[i][0]+m[k]["e" if end else "s"]
    def shots(s, st, headers={}):
        """st = waktu mulai tiap shot (detik)"""
        F = [int(round(x*FPS))+1 for x in st]; Q = s.C["shots"]; assert len(F) == len(Q); s.sh = [dict(id=q["id"], start_frame=a, end_frame=(F[k+1]-1 if k < len(F)-1 else s.NF), lines=q["lines"], micro_header=q["micro_header"], kontrak=[q["start_frame"], q["end_frame"]]) for k, (q, a) in enumerate(zip(Q, F))]; s.t = {q["id"]: (q["start_frame"]-1)/FPS for q in s.sh}; s.hd = []
        for q in s.sh:
            a, z = (q["start_frame"]-1)/FPS, q["end_frame"]/FPS; sw = headers.get(q["id"]); s.hd += [dict(text=q["micro_header"], start=round(a, 3), end=round(sw[0] if sw else z, 3))]+([dict(text=sw[1], start=round(sw[0], 3), end=round(z, 3))] if sw else [])
        s.sfx, s.dlg, s.mus, s.amb = [np.zeros((s.N, 2)) for _ in range(4)]; s.g = np.ones(s.N); s.vak = {}
    def put(s, x, t, g=1., pan=0., buf=None):
        b = s.sfx if buf is None else buf; i = max(0, int(t*SR)); n = min(len(x), s.N-i)
        if n > 0: b[i:i+n, 0] += x[:n]*g*math.sqrt(1-pan); b[i:i+n, 1] += x[:n]*g*math.sqrt(1+pan)
    def ambient(s, kind, a, z, gain=1.):
        i0, i1 = int(a*SR), min(s.N, int(z*SR)); n = i1-i0; t = np.arange(n)/SR; x = np.zeros((n, 2)); br = lp(noise(n), 900, 1); hi = bp(noise(n), 2500, 9000)
        if kind in ("hujan", "hujanluar"):
            k = 1.7 if kind == "hujanluar" else 1; x += np.stack([br*.030*k+hi*.0042*k*1.6, np.roll(br, 9111)*.030*k+np.roll(hi, 7001)*.0042*k*1.6], 1)
            for _ in range(int((z-a)*5)): d = T(.05); q = np.sin(2*np.pi*rng.uniform(900, 3400)*d)*np.exp(-d*110)*rng.uniform(.004, .016); j = rng.integers(0, max(1, n-d.size)); x[j:j+d.size] += q[:min(d.size, n-j), None]
        else: x += (lp(noise(n), 420)*.010)[:, None]
        if kind in ("pagi", "siang"):
            for _ in range(int((z-a)*(1.5 if kind == "pagi" else .5))):
                c = chirp()*rng.uniform(.004, .012); j = rng.integers(0, max(1, n-3*c.size)); p = rng.uniform(-.7, .7)
                for r in range(rng.integers(1, 4)): q = j+r*int(.13*SR); m = min(c.size, n-q); (m > 0) and x.__setitem__(slice(q, q+m), x[q:q+m]+c[:m, None]*np.array([math.sqrt(1-p), math.sqrt(1+p)]))
        if kind in ("bengkel", "subuh"): x += (np.sin(2*np.pi*4300*t)*(np.sin(2*np.pi*17*t) > .1)*(np.sin(2*np.pi*1.3*t) > -.2)*.0022)[:, None]
        if kind in ("bengkel", "hujan", "siang"): x += (np.sin(2*np.pi*100*t)*.0022+np.sin(2*np.pi*200*t)*(.0014 if kind == "bengkel" else .0004))[:, None]
        f = min(n//3, int(.05*SR)); x[:f] *= np.linspace(0, 1, f)[:, None]; x[-f:] *= np.linspace(1, 0, f)[:, None]; s.amb[i0:i1] += x*gain
    def music(s, L):
        for a, z, inten, gg in L: x = seg(a, z, inten)*gg; i = int(a*SR); m = min(len(x), s.N-i); s.mus[i:i+m] += x[:m]
    def vacuum(s, name, a, z): s.vak[name] = (a, z); i, j = int(a*SR), int(z*SR); s.g[i:j] = .10; s.mus[i+int(.15*SR):j] = 0; k = int(.15*SR); s.mus[i:i+k] *= np.linspace(1, 0, k)[:, None]; m = np.ones(s.N); m[i+int(.05*SR):j] = 0; s.sfx *= uniform_filter1d(m, int(.10*SR))[:, None]   # ekor dentuman ikut mati: hening total
    def finish(s, beats, pan={}, mouth={}):
        S, V = s.S, s.V; B = {k: round(float(v), 3) for k, v in beats.items()}; s.amb *= uniform_filter1d(s.g, int(.06*SR))[:, None]; dlg, mus, sfx = s.dlg, s.mus, s.sfx
        for i, (a, e) in S.items(): s.put(V[i]["y"], a, 1., pan.get(V[i]["l"]["speaker"], 0), dlg)
        env = np.abs(dlg).sum(1); k = np.ones(int(.09*SR))/int(.09*SR); m = signal.fftconvolve((signal.fftconvolve(env, k, "same") > .012).astype(float), k, "same").clip(0, 1)[:, None]; mid = signal.sosfilt(signal.butter(2, [700, 4200], "bandpass", fs=SR, output="sos"), mus, axis=0)
        bed = (mus-.5*mid*m)*(1-.42*m)*.70+sfx*(1-.18*m)*.62+s.amb*.95; mix = signal.sosfilt(signal.butter(2, 28, "highpass", fs=SR, output="sos"), dlg*1.2+bed, axis=0); f = int(.35*SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]; gain = 1.
        for _ in range(6):
            y = limit(mix*gain, -3.0); I, P = lufs(y); gain *= 10**((-15-I)/20)
            if abs(I+15) < .06: break
        sf.write(str(s.A/f"SB01_P{s.part}_master.wav"), y, SR, subtype="PCM_24"); [sf.write(str(s.A/"stems"/f"{n}.wav"), x*.7, SR, subtype="PCM_16") for n, x in (("dialog", dlg), ("sfx", sfx), ("musik", mus), ("ambien", s.amb))]
        db = lambda x: round(20*math.log10(np.sqrt((x**2).mean())+1e-9), 1); print(f"MASTER {s.END:.2f}s {s.NF}f I={I} TP={P} | hening", {n: db(y[int((a+.16)*SR):int((z-.02)*SR)]) for n, (a, z) in s.vak.items()}, "| dialog di atas latar (dB)", {i: round(db(dlg[int(a*SR):int(e*SR)]*1.2)-db(bed[int(a*SR):int(e*SR)]), 1) for i, (a, e) in S.items()})
        who = sorted(set(mouth.values())); cur = {w: np.zeros(s.NF+1) for w in who}; h = SR//FPS
        for i, w in mouth.items():
            assert V[i]["l"]["speaker"] == w; a, e = S[i]; y0 = V[i]["y"][:int(V[i]["d"]*SR)]
            for f in range(int(a*FPS)+1, min(s.NF, int(e*FPS)+1)+1): j = int(((f-1)/FPS-a)*SR); q = y0[max(0, j):max(0, j+h)]; cur[w][f] = np.sqrt((q**2).mean()) if q.size else 0
        for w in who: v = cur[w]; cur[w] = np.clip((v-.014)/np.percentile(v[v > .01], 90), 0, 1)
        with open(s.A/f"lipsync_p{s.part}.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["frame"]+who); [w.writerow([i]+[f"{cur[k][i]:.4f}" for k in who]) for i in range(1, s.NF+1)]
        (s.A/f"timeline_p{s.part}.json").write_text(json.dumps(dict(title=s.C["episode"], fps=FPS, total_frames=s.NF, total_duration=s.END, beats=B, headers=s.hd, shots=s.sh, lines=[dict(id=i, speaker=V[i]["l"]["speaker"], start=round(a, 3), end=round(e, 3), tts_text=V[i]["l"]["tts_text"], sub_id=V[i]["l"]["sub_id"], sub_en=V[i]["l"]["sub_en"], words=[dict(word=x["word"], start=round(a+x["s"], 3), end=round(a+x["e"], 3)) for x in V[i]["ws"]]) for i, (a, e) in S.items()]), indent=1, ensure_ascii=False))
        HI = ["../../Part-01/Blender/sb01_core.py", "../../Part-01/Blender/sb01_set.py", f"set_p{s.part}.py", f"../Audio/lipsync_p{s.part}.csv", f"../Audio/timeline_p{s.part}.json"]; (s.PART/"Blender").mkdir(exist_ok=True)
        (s.PART/"Blender/shots_manifest.json").write_text(json.dumps(dict(episode=s.C["episode"], fps=FPS, width=1080, height=1920, shots=[dict(id=q["id"], script=f"shots/render_{q['id'].lower()}.py", start_frame=q["start_frame"], end_frame=q["end_frame"], hash_inputs=HI) for q in s.sh]), indent=1))
        print(json.dumps(B)); [print(q["id"], q["start_frame"], q["end_frame"], f"{(q['end_frame']-q['start_frame']+1)/FPS:.1f}s", "kontrak", q["kontrak"]) for q in s.sh]
