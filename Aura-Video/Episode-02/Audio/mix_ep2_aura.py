"""Varian musik AURA khusus momen Asep. Memakai mix_ep2.py apa adanya (suara, SFX, timing sama), hanya musiknya diganti.
Tidak menimpa master/stem/timeline asli. Keluaran: Asep_Ep2_master_aura.wav, Asep_Ep2_master_tanpa-musik-asep.wav"""
import sys; from pathlib import Path
H = Path(__file__).resolve().parent; src = (H/"mix_ep2.py").read_text()
def rep(a, b):
    global src
    assert src.count(a) == 1, (src.count(a), a); src = src.replace(a, b)
rep('    sf.write(str(A/"clips"/f"{l[\'id\']}.wav"), y, SR, subtype="PCM_24"); V[', '    V[')
rep(' (b["prit2"]+.6, b["sil3_s"], "win", 1.05),', '')
rep('mid = signal.sosfilt(', 'if AURA: mus += aura_track()*(1-DUCK*m)   # turun saat Asep bicara\nmid = signal.sosfilt(')
rep('"Asep_Ep2_master.wav"', 'OUTNAME'); src = src[:src.index('for n, x in (("dialog"')]
src = src.replace("mus = np.zeros((N, 2))", '''SEG = [(b["eye"], b["T4b"], "buka"), (b["T4d"], b["T5"], "jalan"), (b["T5"], b["sil3_s"], "drop"), (b["T5c"], b["T6"], "akhir"), (b["T7"], b["end"]-.08, "tatap")]
def aura_track():
    out = np.zeros((N, 2)); bt = 60/92.; st = bt/4; hz = lambda n: 55*2**(n/12)
    CH = [(0, [24, 31, 36, 39]), (-4, [20, 27, 32, 36]), (5, [29, 32, 36, 41]), (-5, [19, 26, 31, 35])]; ARP = [0, 2, 1, 3, 2, 0, 3, 1]
    def pluck(f, d=1.5): q = T(d); return sum(np.sin(2*np.pi*f*k*q*(1+.0004*k*k)+k)*np.exp(-q*(2.2+1.5*k))/k**1.25 for k in range(1, 8))*np.minimum(q/.003, 1)
    def e808(f0, f1, d): q = T(d); f = f1+(f0-f1)*np.exp(-q*14)+38*np.exp(-q*55); x = np.tanh(3.4*sweep(f)*np.exp(-q*1.5)+.35*np.exp(-q*3)); return lp(x, 1500)*np.minimum(q/.003, 1)*np.clip((d-q)/.04, 0, 1)
    def bell(f): q = T(.45); return bp(np.tanh(2*(signal.square(2*np.pi*f*q)+signal.square(2*np.pi*f*1.483*q))), 700, 5200)*np.exp(-q*11)
    def clap(): q = T(.35); e = sum(np.where(q > o, np.exp(-np.maximum(q-o, 0)*w), 0) for o, w in ((0, 90), (.011, 90), (.023, 17))); return verb(bp(noise(q.size), 900, 6500)*e*.4, .9, .35, 5000, 5.5, 6)
    def choir(root, d):   # paduan "aa" sintetis: gergaji detune lewat formant
        q = T(d); x = sum(signal.sawtooth(2*np.pi*hz(root+n)*(1+c)*q+i*k) for i, n in enumerate((12, 19, 24, 27 if root in (0, 5) else 28)) for k, c in enumerate((-.005, .004, .0)))
        return (bp(x, 560, 860)*1.+bp(x, 1050, 1350)*.5+lp(x, 260)*.25)*np.minimum(q/.12, 1)*np.clip((d-q)/.10, 0, 1)*.10
    for a, z, m in SEG:
        n = int((z-a)*SR); x = np.zeros((n+SR*3, 2)); wet = np.zeros(n+SR*3)
        def add(s, t, g, p=0.):
            i = int(t*SR); k = min(len(s), len(x)-i)
            if i < n and k > 0: x[i:i+k, 0] += s[:k]*g*math.sqrt(1-p); x[i:i+k, 1] += s[:k]*g*math.sqrt(1+p)
        k = 0
        add(lp(noise(int(.5*SR)), 900)*np.exp(-T(.5)*9), 0, .28)                                  # hentakan masuk
        while k*st < z-a-.02:
            t = k*st; r, no = CH[(k//8) % 4]; s = k % 16
            if k % 8 == 0: add(choir(r, 8*st), t, 2.0 if m != "drop" else 2.3); add(e808(hz(r+12), hz(r), 7*st), t, .50)
            if k % 8 == 5 and m in ("jalan", "drop"): add(e808(hz(r+7), hz(r), 2.6*st), t, .40)
            if k % 2 == 0: p = pluck(hz(no[ARP[(k//2) % 8]])); add(p, t, .44, .25*(-1)**(k//2)); add(p, t+st*3, .16, -.4*(-1)**(k//2))
            if s % 8 == 4 and m in ("jalan", "drop"): add(clap(), t, .42)
            if m == "drop": add(bp(noise(int(.05*SR)), 7000, 14000)*np.exp(-T(.05)*(60 if k % 4 else 35)), t, .15, .2); 
            if m == "drop" and s in (0, 3, 6, 10, 12, 14): add(bell(hz({0: 36, 3: 39, 6: 43, 10: 41, 12: 39, 14: 35}[s])), t, .17, -.15)
            k += 1
        dr = signal.sosfilt(signal.butter(2, 180, "highpass", fs=SR, output="sos"), x, axis=0); w = np.stack([verb(dr[:, c], 1.6, .9, 3800, 2.6, 20+c)[:len(x)] for c in (0, 1)], 1); x = x+.28*w; x = x[:n]
        if m in ("buka", "jalan", "tatap") and m != "jalan":                                          # tape-stop di ujung
            d = int(.30*SR); u = np.linspace(0, 1, d); pos = (n-d)+d*(u-.5*u*u); x[n-d:] = np.stack([np.interp(pos, np.arange(n), x[:, c]) for c in (0, 1)], 1)*(1-u**3)[:, None]
        q = int(.012*SR); x[-q:] *= np.linspace(1, 0, q)[:, None]; x[:48] *= np.linspace(0, 1, 48)[:, None]
        i = int(a*SR); out[i:i+n] += np.tanh(x*1.15)*{"buka": 1.05, "jalan": .95, "drop": .95, "akhir": 1.05, "tatap": 1.0}[m]
    return out
mus = np.zeros((N, 2))''', 1)
for on, name in ((True, "Asep_Ep2_master_aura.wav"), (False, "Asep_Ep2_master_tanpa-musik-asep.wav")):
    g = {"__name__": "mix", "__file__": str(H/"mix_ep2.py"), "AURA": on, "OUTNAME": name, "DUCK": .66}; exec(compile(src, "mix_aura", "exec"), g)
    if on:
        import numpy as np, soundfile as sf
        rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
        bb = lambda x: g["bp"](x, 300, 4000)
        for i in ("L09", "L11", "L12", "L13"):
            s, e = [int(v*48000) for v in g["S"][i]]; d = bb(g["dlg"][s:e].mean(1)*1.18); mu = bb((((g["mus"]-.55*g["mid"]*g["m"])*(1-.45*g["m"])*.62)[s:e]).mean(1)); on_ = np.convolve(np.abs(d), np.ones(960)/960, "same") > .02; print(i, "dialog di atas musik saat bicara, 300-4000 Hz:", round(rms(d[on_])-rms(mu[on_]), 1), "dB")
        full = lambda a, z: round(rms(bb(g["y"][int(a*48000):int(z*48000)].mean(1))), 1); print("pita speaker HP:", {m: full(a, z) for a, z, m in g["SEG"]}, "koplo jalanan:", full(10.55, 10.9), "bos:", full(20, 24))
        print("SEG", [(round(a, 2), round(z, 2), m) for a, z, m in g["SEG"]])
