"""Pasang file lagu milikmu ke momen aura Asep, otomatis pas beat. Pakai: python tempel_lagu.py lagu.mp3 keluaran.mp4 [detik_drop] [detik_buka_mata]
Potongan selalu mulai tepat di beat; drop lagu jatuh di detik 38,43 (Asep berdiri membawa tongkat). Musik mengecil saat Asep bicara."""
import subprocess, sys; from pathlib import Path
import numpy as np
from scipy import signal
H = Path(__file__).resolve().parent; SONG, OUT = sys.argv[1], sys.argv[2]; SR = 48000; HOP = 480; FR = SR/HOP
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", SONG, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
_, _, Z = signal.stft(x.mean(1), SR, nperseg=2048, noverlap=2048-HOP); M = np.log1p(80*np.abs(Z)); on = np.maximum(np.diff(M, axis=1), 0).sum(0); on = np.r_[0, on]; on = np.maximum(on-np.convolve(on, np.ones(50)/50, "same"), 0); on /= on.std()+1e-9
def score(bpm):  # sisir beat + setengah beat; kembalikan nilai & fase terbaik
    p = 60/bpm*FR; ph = np.arange(0, p, 1.); idx = np.arange(int((len(on)-p)/p)); v = [np.interp(o+idx*p, np.arange(len(on)), np.convolve(on, [.5, 1, .5], "same")).mean() for o in ph]; j = int(np.argmax(v)); return v[j], ph[j]
c = np.arange(70, 180, .5); s = np.array([score(b)[0]*np.exp(-.5*(np.log2(b/118)/.9)**2) for b in c]); b0 = c[s.argmax()]
fine = np.arange(b0-.5, b0+.5, .02); bpm = fine[np.argmax([score(b)[0] for b in fine])]; phase = score(bpm)[1]/FR; P = 60/bpm
beats = np.arange(phase, len(x)/SR, P); low = signal.sosfilt(signal.butter(2, 160, "lowpass", fs=SR, output="sos"), x.mean(1))**2; ful = x.mean(1)**2; C1, C2 = np.r_[0, np.cumsum(low)], np.r_[0, np.cumsum(ful)]
def en(C, a, z): a, z = [int(np.clip(v, 0, len(x)/SR)*SR) for v in (a, z)]; return 10*np.log10((C[z]-C[a])/max(z-a, 1)+1e-7)
fast = signal.sosfiltfilt(signal.butter(2, 30, "lowpass", fs=SR, output="sos"), np.abs(x.mean(1)))
def onset(t):  # titik serangan persis di sekitar t (kenaikan energi tercuram, mundur 10 ms)
    a = int(max(0, t-.35)*SR); d = np.diff(fast[a:int((t+.35)*SR)][::48]); return (a+int(d.argmax())*48)/SR-.010
if len(sys.argv) > 3: drop = onset(float(sys.argv[3]))
else:
    ok = [t for t in beats if 3.2 < t < len(x)/SR-4.6] or [beats[0]]; drop = max(ok, key=lambda t: (en(C1, t, t+4)-en(C1, t-3, t))+(en(C2, t, t+4)-en(C2, t-3, t))+.8*en(C2, t, t+4))
print(f"beat terdekat ke drop: {beats[np.abs(beats-drop).argmin()]:.3f}s"); print(f"LAGU {len(x)/SR:.1f}s  {bpm:.2f} BPM  drop {drop:.2f}s")
src = (H/"mix_ep2_aura.py").read_text(); src = src[:src.index("for on, name in")]; g = {"__name__": "x", "__file__": str(H/"mix_ep2_aura.py")}; exec(src, g); code = g["src"].replace("aura_track()*(1-DUCK*m)", "lagu()*(1-DUCK*m)")
def lagu():
    N, SEG, b, bp = E["N"], E["SEG"], E["b"], E["bp"]; ref = E["aura_track"](); out = np.zeros((N, 2)); T5 = b["T5"]
    LV = {}; PR = []; snap = lambda t: beats[np.abs(beats-t).argmin()]
    start = {"buka": onset(float(sys.argv[4])) if len(sys.argv) > 4 else max(beats[0], snap(drop-8*P)), "jalan": drop-(T5-b["T4d"]), "drop": drop, "akhir": drop, "tatap": drop}   # jalan->drop menyambung mulus
    for a, z, m in SEG:
        n = int((z-a)*SR); i = int(round(start[m]*SR)); y = np.zeros((n, 2)); k = min(n, len(x)-max(i, 0)); y[max(-i, 0):max(-i, 0)+k] = x[max(i, 0):max(i, 0)+k][:n-max(-i, 0)]
        q = int(.004*SR); y[:q] *= np.linspace(0, 1, q)[:, None]; q = int((.004 if m == "jalan" else .03)*SR); y[-q:] *= np.linspace(1, 0, q)[:, None]
        if m in ("buka", "tatap"): d = int(.30*SR); u = np.linspace(0, 1, d); pos = (n-d)+d*(u-.5*u*u); y[n-d:] = np.stack([np.interp(pos, np.arange(n), y[:, c]) for c in (0, 1)], 1)*(1-u**3)[:, None]
        lv = np.sqrt((bp(y.mean(1), 300, 4000)**2).mean())+1e-9; LV[m] = lv; j = int(a*SR); PR.append((j, n, y, m)); print(f"  {m:6s} video {a:5.2f}-{z:5.2f}s <- lagu {start[m]:6.2f}s")
    for j, n, y, m in PR: out[j:j+n] += y*np.clip(LV["drop"]*(.9 if m in ("buka", "jalan") else 1)/LV[m], .5, 2.)*(LV["drop"] > 0)
    A_, Z_ = int(T5*SR), int(b["sil3_s"]*SR); r = lambda v: np.sqrt((bp(v[A_:Z_].mean(1), 300, 4000)**2).mean()); return out*r(ref)/(r(out)+1e-9)
name = "Asep_Ep2_master_lagu.wav"; E = {"__name__": "mix", "__file__": str(H/"mix_ep2.py"), "AURA": True, "OUTNAME": name, "DUCK": .70, "lagu": lagu}; exec(compile(code, "mix_lagu", "exec"), E)
subprocess.check_call([sys.executable, str(H.parents[2]/"Studio/Alat/mux_subtitles_ffmpeg.py"), "--fix-audio-only", "--video", str(H.parent/"Output/Asep_Ep2_JuruParkirSemesta_FINAL.mp4"), "--audio", str(H/name), "--out", OUT])
