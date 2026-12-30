"""lompat.py video.mp4: cari kedipan satu frame dan lompatan gambar di luar pergantian kamera, semua frame."""
import subprocess as sp, sys, numpy as np
W, H = 108, 192
r = sp.run(["nice", "-n", "15", "ffmpeg", "-v", "error", "-i", sys.argv[1], "-vf", f"crop=iw:ih*0.5:0:0,scale={W}:{H//2}", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
X = np.frombuffer(r, np.uint8).reshape(-1, H//2, W).astype("f4"); n = len(X)
d1 = np.abs(X[1:]-X[:-1]).mean((1, 2)); d2 = np.abs(X[2:]-X[:-2]).mean((1, 2))
kedip = [i+2 for i in range(n-2) if min(d1[i], d1[i+1]) > 1.2 and d2[i] < .5*min(d1[i], d1[i+1])]
lok = [np.median(np.r_[d1[max(0, i-6):i], d1[i+1:i+7]]) for i in range(n-1)]
lompat = [(i+2, round(float(d1[i]), 1), round(float(lok[i]), 1)) for i in range(n-1) if d1[i] > 3 and d1[i] > 5*lok[i]+1]
print(n, "frame; kedip satu frame:", kedip); print("potongan/lompatan:", lompat)
