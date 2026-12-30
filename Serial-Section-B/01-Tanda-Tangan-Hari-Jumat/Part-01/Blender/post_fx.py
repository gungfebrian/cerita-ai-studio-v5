"""Pos-proses frame JPEG di folder sementara: vhs (PAUSE beku + REW = frame shot diputar mundur) | tamat (redup + kartu)."""
import sys, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
kind, d = sys.argv[1], Path(sys.argv[2]); f0, fa, fb, f1 = map(int, sys.argv[3:7]); P = lambda f: d/f"frame_{f:04d}.jpg"; S = "/System/Library/Fonts/Supplemental/"; rng = np.random.default_rng(9)
def save(a, f): Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(P(f), quality=96, subsampling=0)
if kind == "vhs":
    src = {f: P(f) for f in range(f0, fa+1)}; base = np.asarray(Image.open(P(fa)).convert("RGB")).astype(np.float32); H, W, _ = base.shape; sc = (.86+.14*(np.arange(H) % 4 < 2))[:, None, None]; f_ = ImageFont.truetype(S+"Courier New Bold.ttf", 104); f2 = ImageFont.truetype(S+"Courier New Bold.ttf", 54); n = f1-fb+1
    for f in range(fa+1, f1+1):
        rew = f >= fb; k = f-(fb if rew else fa)
        if rew: u = (k+1)/n; a = np.asarray(Image.open(src[int(round(fa-(fa-f0)*u**1.25))]).convert("RGB")).astype(np.float32) if int(round(fa-(fa-f0)*u**1.25)) != fa else base.copy()
        else: a = base.copy()
        sh = (15 if rew else 6)+int(4*rng.random()); a = np.stack([np.roll(a[..., 0], sh, 1), a[..., 1], np.roll(a[..., 2], -sh, 1)], -1); a = a*.86+a.mean(2, keepdims=True)*.14
        for _ in range(5 if rew else 1):   # pita tracking yang bergeser
            y = int((rng.random()*.5+(k*(.17 if rew else .03)) % 1) % 1*H); h = int(rng.integers(26, 120 if rew else 44)); s = slice(y, min(H, y+h)); off = int(rng.integers(-120, 120) if rew else rng.integers(-26, 26)); a[s] = np.roll(a[s], off, 1)*.75+rng.normal(70, 60, (a[s].shape[0], W//6+1, 1)).repeat(6, 1)[:, :W]*(.55 if rew else .3)
        j = (np.sin(np.arange(H)*.013+f*1.7)*(9 if rew else 2.5)+rng.normal(0, 1.6 if rew else .5, H)).astype(int); a = a[np.arange(H)[:, None], (np.arange(W)[None]+j[:, None]) % W]; a = a*sc+rng.normal(0, 9 if rew else 5, (H, W, 1)); a[-46:] = np.roll(a[-46:], 160, 1)*.6+60*rng.random((46, W, 1))
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); t = Image.new("RGBA", (W, H), (0,0,0,0)); g = ImageDraw.Draw(t); y = 320
        if rew:
            if (k//4) % 4 != 3 or k < 6: [g.polygon([(70+q*62, y+52), (128+q*62, y+8), (128+q*62, y+96)], fill=(255,255,255,255)) for q in (0, 1)]
            g.text((226, y-6), "REW", font=f_, fill=(255,255,255,255)); u = (k+1)/n; mn = 20*60+48-u*(48*60+0)*1.; day = ["RABU", "KAMIS", "JUMAT"][2-min(2, int(u*2.6))]; hh = int((20.8-u*47.1) % 24); mm = int((48-u*2828) % 60); hh, mm, day = (21, 40, "RABU") if u > .93 else (hh, mm, day); g.text((74, y+112), f"{day} {hh:02d}:{mm:02d}", font=f2, fill=(255,240,190,255))
        else: [g.rectangle((76+q*46, y+6, 104+q*46, y+98), fill=(255,255,255,255)) for q in (0, 1)]; g.text((196, y-6), "PAUSE", font=f_, fill=(255,255,255,255)); g.text((74, y+112), "JUMAT 20:48", font=f2, fill=(255,240,190,255))
        s = Image.new("RGBA", (W, H), (0,0,0,0)); s.putalpha(t.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, int(v*1.4)))); im = Image.alpha_composite(Image.alpha_composite(im.convert("RGBA"), s), t).convert("RGB"); im.save(P(f), quality=96, subsampling=0)
else:
    W, H = Image.open(P(fa)).size; c = Image.new("RGBA", (W, H), (0,0,0,0)); g = ImageDraw.Draw(c); fb_ = ImageFont.truetype(S+"Georgia Bold.ttf", 82); fs = ImageFont.truetype(S+"Georgia Bold.ttf", 60); y = 560; g.text((W/2, y), "BERSAMBUNG", font=fb_, fill=(255,214,70,255), anchor="ma"); g.rectangle((W/2-150, y+126, W/2+150, y+130), fill=(255,214,70,220))
    for i, l in enumerate((sys.argv[7:] or ["Apa jebakan di", "halaman keempat", "akta CV itu?"])): g.text((W/2, y+172+i*82), l, font=fs, fill=(250,248,240,255), anchor="ma")
    sh = Image.new("RGBA", (W, H), (0,0,0,0)); sh.putalpha(c.getchannel("A").filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(230, int(v*1.5)))); c = Image.alpha_composite(sh, c); A = c.getchannel("A")
    for f in range(fa, f1+1):
        u = min(1, (f-fa)/16); u = u*u*(3-2*u); v = min(1, max(0, (f-fa-9)/12)); a = np.asarray(Image.open(P(f)).convert("RGB")).astype(np.float32)*(1-.74*u); im = Image.fromarray(a.astype(np.uint8)).convert("RGBA"); q = c.copy(); q.putalpha(A.point(lambda x: int(x*v))); Image.alpha_composite(im, q).convert("RGB").save(P(f), quality=96, subsampling=0)
