"""frame + campur.wav + cues.json -> MP4 pilot, lalu ukur berkas jadi. python3 rakit.py 06"""
import json, re, subprocess as sp, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.dont_write_bytecode = True
P = Path(__file__).resolve().parent; LAB = P.parents[1]; sys.path.insert(0, str(LAB))
from render_orchestrator_v6 import caption_strips
A = LAB.parents[1]/"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-01/Audio"; FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
def ukur_suara(f):
    r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-map", "0:a", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr; r = r[r.rfind("Summary"):]
    return float(re.search(r"I:\s+(-?[\d.]+)", r)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", r)[1])
def pcm(f, ss=0, t=None, rate=8000):
    c = ["ffmpeg", "-v", "error", "-ss", str(ss)]+(["-t", str(t)] if t else [])+["-i", str(f), "-vn", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]; return np.frombuffer(sp.run(c, stdout=sp.PIPE, check=True).stdout, "<f4")
TL = json.loads((A/"timeline_p01.json").read_text()); BEAT = TL["beats"]; FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
def berkas(f): n = next(s["id"][2:] for s in TL["shots"] if s["start_frame"] <= f <= s["end_frame"]); return P/f"frames/{n}/frame_{f:04d}.jpg"
def gambar(f):
    """Frame jadi. Dua bagian tidak dirender 3D: mundur waktu di Sh02 dan kartu penutup di Sh08."""
    t = (f-1)/24; akhir02 = next(s["end_frame"] for s in TL["shots"] if s["id"] == "Sh02")/24
    if BEAT["jeda"] <= t < akhir02:
        beku = int(BEAT["jeda"]*24) | 1; u = (t-BEAT["rew"])/(akhir02-BEAT["rew"]); n = beku if u < 0 else max(149, beku-2*int(95*u**1.32)); x = np.array(Image.open(berkas(n)).convert("RGB"))
        x[::3] = (x[::3]*.7).astype("uint8"); x[:, :, 0] = np.roll(x[:, :, 0], 3, 1); im = Image.fromarray(x); ImageDraw.Draw(im).text((165, 149), "48 JAM SEBELUMNYA", anchor="mm", font=ImageFont.truetype(FONT, 21), fill="white", stroke_width=2, stroke_fill="black"); return im
    if t > BEAT["tamat"]:
        im = Image.open(berkas(int(BEAT["tamat"]*24)-1 | 1)).convert("RGB"); d = t-BEAT["tamat"]; im = Image.blend(im.filter(ImageFilter.GaussianBlur(min(8, d*11))), Image.new("RGB", im.size, "#0d1a25"), min(.8, d*1.2))
        if d > .47: ImageDraw.Draw(im).text((165, 276), "BERSAMBUNG", anchor="mm", font=ImageFont.truetype(FONT, 27), fill="#ffda55")
        return im
    return Image.open(berkas(f)).convert("RGB")
def main(nn):
    semua = nn == "semua"; q = dict(start_frame=1, end_frame=TL["shots"][-1]["end_frame"]) if semua else next(s for s in TL["shots"] if s["id"] == "Sh"+nn); F = list(range(q["start_frame"] | 1, q["end_frame"]+1, 2)); t0, dur = (F[0]-1)/24, len(F)/12
    lost = [f for f in F if not berkas(f).is_file()]; assert not lost, f"frame hilang {lost[:5]}"; nama = "Part" if semua else "Sh"+nn
    cues = [c for c in json.loads((P/"cues.json").read_text()) if c["end"] > t0 and c["start"] < t0+dur]; sub = P/"keluar/sub"; sub.mkdir(parents=True, exist_ok=True)
    cues = [{**c, "start": max(0, c["start"]-t0), "end": min(dur, c["end"]-t0)} for c in cues if min(dur, c["end"]-t0)-max(0, c["start"]-t0) >= .3]; caption_strips(cues, sub, 360, dur); lay = [(l, Image.open(l["file"]).convert("RGBA")) for l in json.loads((sub/"caption_layout.json").read_text())]
    bersih, akhir = P/f"keluar/SB01_P01_{nama}_V62_bersih.mp4", P/f"keluar/SB01_P01_{nama}_V62.mp4"; enc = ["-c:v", "libx264", "-threads", "2", "-crf", "16", "-pix_fmt", "yuv420p"]
    gain = 0.
    for _ in range(4):  # -15 LUFS, puncak MP4 di bawah -1,5 dBTP sesudah AAC
        sp.run([*FF, "-ss", str(t0), "-t", str(dur), "-i", str(P/"keluar/campur.wav"), "-af", f"volume={gain}dB,alimiter=limit=0.74:level=false:attack=5:release=60", "-ar", "48000", "-c:a", "aac", "-b:a", "256k", str(P/"keluar/_a.m4a")], check=True); I, tp = ukur_suara(P/"keluar/_a.m4a")
        if abs(I+15) < .15: break
        gain += -15-I
    for f, burn in ((bersih, False), (akhir, True)):
        c = sp.Popen([*FF, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "360x640", "-r", "12", "-i", "-", "-i", str(P/"keluar/_a.m4a"), "-map", "0:v", "-map", "1:a", *enc, "-c:a", "copy", "-movflags", "+faststart", str(f)], stdin=sp.PIPE)
        for i, n in enumerate(F):
            im = gambar(n)
            if burn:
                for l, s in lay:
                    if l["start"] <= i/12 < l["end"]: im.paste(s, (0, l["y"]), s); break
            c.stdin.write(im.tobytes())
        c.stdin.close(); assert c.wait() == 0
    (P/"keluar/_a.m4a").unlink(); I, tp = ukur_suara(akhir); info = json.loads(sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,nb_frames", "-of", "json", str(akhir)]))["streams"][0]
    a, b = pcm(akhir), pcm(P/"keluar/campur.wav", t0, dur); n = min(len(a), len(b)); k = np.fft.irfft(np.fft.rfft(a[:n], 2*n)*np.conj(np.fft.rfft(b[:n], 2*n))); s = int(np.argmax(np.abs(k))); s = s-2*n if s > n else s
    ucap = json.loads((P/"ucapan.json").read_text()); d = pcm(P/"keluar/dialog.wav", rate=24000); R = range(F[0], F[-1]+1)  # tiap frame 24 fps, jendela tepat satu frame
    mulut = np.array([ucap.get(str(f), ["", 0])[1] for f in R]); e = np.array([np.sqrt(np.mean(d[(f-1)*1000:f*1000]**2)) for f in R]); giliran = np.array([any(l["speaker"] != "narator" and l["start"]*24 <= f-1 < l["end"]*24 for l in TL["lines"]) for f in R])  # hanya saat tokoh bicara
    g = [json.loads((P/f"cek/gerak_{k}.json").read_text()) for k in ([s["id"][2:] for s in TL["shots"]] if semua else [nn])]; g = dict(jarak_maks_mm=max(k["jarak_maks_mm"] for k in g), miring_maks_deg=max(k["miring_maks_deg"] for k in g), mebel_terdekat_mm=min((k["mebel_terdekat_mm"] for k in g if k["mebel_terdekat_mm"] is not None), default=None)); on = mulut > 0; hasil = dict(shot=nn, frame=int(info["nb_frames"]), frame_target=len(F), lufs=I, puncak_dbtp=tp, mulut_terbuka_saat_narator=int((mulut[~giliran] > .025).sum()), geser_audio_ms=round(s/8, 1), sinkron_mulut=round(float(np.corrcoef(mulut[giliran], e[giliran])[0, 1]), 2) if on.any() else None, gerak=g, subtitle=[dict(t=[round(l["start"], 2), round(l["end"], 2)], y=[round(l["bounds"][1]/640, 3), round(l["bounds"][3]/640, 3)]) for l, _ in lay])
    gagal = [m for bad, m in ((hasil["frame"] != len(F), "jumlah frame"), (tp > -1.5, "puncak suara"), (abs(I+15) > .5, "kenyaringan"), (abs(s/8) > 10, "geser audio"), (on.any() and hasil["sinkron_mulut"] < .55, "sinkron mulut"), (g["jarak_maks_mm"] > 12, "genggaman"), (g["miring_maks_deg"] > 12, "cangkir miring"), ((g["mebel_terdekat_mm"] or 99) < 0, "tangan masuk mebel")) if bad]
    hasil["gagal"] = gagal; (P/f"cek/hasil_{nn}.json").write_text(json.dumps(hasil, indent=1)); print(f"[SELESAI] {akhir.name} {I} LUFS {tp} dBTP geser {hasil['geser_audio_ms']} ms mulut {hasil['sinkron_mulut']} gagal={gagal}")
    pick = [F[int(i*(len(F)-1)/11)] for i in range(12)] if not semua else [F[int(i*(len(F)-1)/47)] for i in range(48)]; sheet = Image.new("RGB", (6*216, len(pick)//6*400), "#23313a")
    for i, n in enumerate(pick):
        im = gambar(n); j = F.index(n)
        for l, s_ in lay:
            if l["start"] <= j/12 < l["end"]: im.paste(s_, (0, l["y"]), s_)
        sheet.paste(im.resize((216, 384)), (i % 6*216, i//6*400)); ImageDraw.Draw(sheet).text((i % 6*216+5, i//6*400+386), str(n), fill="white")
    sheet.save(P/f"cek/lembar_{nn}.jpg", quality=92)
    if gagal: raise SystemExit("Error: gagal "+", ".join(gagal))
if __name__ == "__main__": main(sys.argv[1])
