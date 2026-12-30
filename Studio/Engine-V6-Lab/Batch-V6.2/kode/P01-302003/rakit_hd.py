"""frame HD + campur.wav + cues.json -> MP4 final 1080x1920 24 fps, lalu ukur berkas jadi. rakit_hd.py P02 [lihat 1,200,...]"""
import json, re, subprocess as sp, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.dont_write_bytecode = True
EP = sys.argv[1]; B = Path(__file__).resolve().parent; P = B/EP; LAB = B.parent; sys.path.insert(0, str(LAB)); FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
from render_orchestrator_v6 import caption_strips
TL = json.loads((P/"Audio/timeline_pe03.json" if EP == "E03" else LAB.parents[1]/f"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-{EP[1:]}/Audio/timeline_{EP.lower()}.json").read_text()); SH = [(s["id"][2:], s["start_frame"], s["end_frame"]) for s in TL["shots"]]; NF = SH[-1][2]; BEAT = TL["beats"]
NAMA = {"P01": "SB01_P01_JanganHentikanOrangSerakah", "P02": "SB01_P02_SarapanDariPengkhianat", "P03": "SB01_P03_SaksiJamSebelasMalam", "E03": "BangAsep_MimpiDemam"}[EP]; S = "/System/Library/Fonts/Supplemental/"
# kartu penutup: frame mulai, pertanyaan
KARTU = {"P01": (round(BEAT.get("tamat", 0)*24)+1, []), "P02": (NF-44, ["Siapa saksi", "yang tidur di", "pos belakang?"]), "P03": (NF-44, ["Fitnah keji apa", "di depan makam", "ayah Damar?"])}.get(EP)
def shot(f): return next(n for n, a, b in SH if a <= f <= b)
def berkas(f):
    n = shot(f); d = P/f"hd/{n}_post"
    jadi = (d if (EP, n) == ("P01", "02") and d.is_dir() else P/f"hd/{n}")/f"frame_{f:04d}.jpg"; uji = P/f"cek/hd_{n}_{f:04d}.jpg"
    return uji if "lihat" in sys.argv and not jadi.is_file() and uji.is_file() else jadi
def kartu():
    c = Image.new("RGBA", (1080, 1920)); g = ImageDraw.Draw(c); y = 560 if KARTU[1] else 760; g.text((540, y), "BERSAMBUNG", font=ImageFont.truetype(S+"Georgia Bold.ttf", 82), fill=(255, 214, 70, 255), anchor="ma"); g.rectangle((390, y+126, 690, y+130), fill=(255, 214, 70, 220))
    for i, l in enumerate(KARTU[1]): g.text((540, y+172+i*82), l, font=ImageFont.truetype(S+"Georgia Bold.ttf", 60), fill=(250, 248, 240, 255), anchor="ma")
    b = Image.new("RGBA", c.size); b.putalpha(c.getchannel("A").filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(230, int(v*1.5)))); return Image.alpha_composite(b, c)
C = kartu() if KARTU else None
def gambar(f):
    im = Image.open(berkas(f)).convert("RGB")
    if im.size != (1080, 1920): im = im.resize((1080, 1920))
    if EP == "P01" and round(BEAT["rew"]*24)+1 <= f <= SH[1][2]: ImageDraw.Draw(im).text((495, 600), "48 JAM SEBELUMNYA", anchor="mm", font=ImageFont.truetype(S+"Arial Bold.ttf", 63), fill="white", stroke_width=5, stroke_fill="black")
    if KARTU and f >= KARTU[0]:
        u = min(1, (f-KARTU[0])/14); u = u*u*(3-2*u); v = min(1, max(0, (f-KARTU[0]-5)/9)); im = Image.eval(im, lambda x: int(x*(1-.74*u))); q = C.copy(); q.putalpha(C.getchannel("A").point(lambda x: int(x*v))); im.paste(q, (0, 0), q)
    return im
def ukur_suara(f):
    r = sp.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-map", "0:a", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr; r = r[r.rfind("Summary"):]
    return float(re.search(r"I:\s+(-?[\d.]+)", r)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", r)[1])
def pcm(f, rate=8000): return np.frombuffer(sp.run(["ffmpeg", "-v", "error", "-i", str(f), "-vn", "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], stdout=sp.PIPE, check=True).stdout, "<f4")
def strip():
    sub = P/"keluar/sub_hd"; sub.mkdir(parents=True, exist_ok=True); [f.unlink() for f in sub.glob("subtitle_*.png")]
    caption_strips(json.loads((P/"cues.json").read_text()), sub, 1080, NF/24); return [(l, Image.open(l["file"]).convert("RGBA")) for l in json.loads((sub/"caption_layout.json").read_text())]
def tempel(im, f, lay):
    for l, s in lay:
        if l["start"] <= (f-.5)/24 < l["end"]: im.paste(s, (0, l["y"]), s); break
    return im
def lembar(F, lay, out, kol=8, w=190):
    h = w*16//9; sheet = Image.new("RGB", (kol*w, -(-len(F)//kol)*(h+16)), "#23313a")
    for i, f in enumerate(F): x, y = i % kol*w, i//kol*(h+16); sheet.paste(tempel(gambar(f), f, lay).resize((w, h)), (x, y)); ImageDraw.Draw(sheet).text((x+4, y+h+2), str(f), fill="white")
    sheet.save(out, quality=90)
def main():
    lay = strip()
    if "lihat" in sys.argv: F = [int(x) for x in sys.argv[3].split(",")]; return lembar(F, lay, P/"cek/lihat.jpg", min(4, len(F)), 380)
    hilang = [f for f in range(1, NF+1) if not berkas(f).is_file()]; assert not hilang, f"frame hilang {len(hilang)}: {hilang[:5]}"
    gain, m4a, akhir = 0., P/"keluar/_hd.m4a", P/f"keluar/{NAMA}_V62_FINAL_HD.mp4"
    for _ in range(5):  # -15 LUFS, puncak MP4 di bawah -1,5 dBTP sesudah AAC
        sp.run([*FF, "-i", str(P/"keluar/campur.wav"), "-af", f"volume={gain}dB,alimiter=limit=0.74:level=false:attack=5:release=60,apad,atrim=end={NF/24}", "-ar", "48000", "-c:a", "aac", "-b:a", "256k", str(m4a)], check=True); I, tp = ukur_suara(m4a)
        if abs(I+15) < .12: break
        gain += -15-I
    tmp = akhir.with_suffix(".baru.mp4")
    c = sp.Popen([*FF, "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "24", "-i", "-", "-i", str(m4a), "-map", "0:v", "-map", "1:a", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast", "-threads", "4", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", str(tmp)], stdin=sp.PIPE)
    luma = []; beku = []; lalu = None
    for f in range(1, NF+1):
        im = gambar(f); k = np.asarray(im.resize((54, 96)).convert("L"), "f4"); luma.append((float(k.mean()), float(k.std()))); 
        if lalu is not None and np.abs(k-lalu).max() < .5: beku.append(f)
        lalu = k; c.stdin.write(tempel(im, f, lay).tobytes())
    c.stdin.close(); assert c.wait() == 0; m4a.unlink(); tmp.replace(akhir); periksa(akhir, lay, luma, beku)
def periksa(akhir, lay, luma, beku):
    I, tp = ukur_suara(akhir); info = json.loads(sp.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,nb_frames,avg_frame_rate,duration", "-of", "json", str(akhir)]))["streams"]; v, a = (next(s for s in info if s["codec_type"] == k) for k in ("video", "audio"))
    x, y = pcm(akhir), pcm(P/"keluar/campur.wav"); n = min(len(x), len(y)); k = np.fft.irfft(np.fft.rfft(x[:n], 2*n)*np.conj(np.fft.rfft(y[:n], 2*n))); s = int(np.argmax(np.abs(k))); s = s-2*n if s > n else s
    ucap = json.loads((P/"ucapan.json").read_text()); d = pcm(P/"keluar/dialog.wav", 24000); R = range(1, NF+1); mulut = np.array([ucap.get(str(f), ["", 0])[1] for f in R]); e = np.array([np.sqrt(np.mean(d[(f-1)*1000:f*1000]**2)) if len(d) >= f*1000 else 0 for f in R]); bicara = np.array([any(l["speaker"] not in ("narator", "tanah") and l["start"]*24 <= f-1 < l["end"]*24 for l in TL["lines"]) for f in R])
    L = np.array(luma); awal = {a for _, a, _ in SH}; loncat = sorted(((round(abs(L[i, 0]-L[i-1, 0]), 1), i+1) for i in range(1, len(L)) if i+1 not in awal), reverse=True)[:8]; gelap = [i+1 for i in range(len(L)) if L[i, 0] < 4 or L[i, 1] < 2]
    hasil = dict(berkas=akhir.name, ukuran=f"{v['width']}x{v['height']}", fps=v["avg_frame_rate"], frame=int(v["nb_frames"]), target=NF, durasi_video=float(v["duration"]), durasi_audio=float(a["duration"]), lufs=I, puncak_dbtp=tp, geser_audio_ms=round(s/8, 1), sinkron_mulut=round(float(np.corrcoef(mulut[bicara], e[bicara])[0, 1]), 2), mulut_terbuka_saat_narator=int((mulut[~bicara] > .07).sum()), frame_gelap=gelap[:10], frame_beku=len(beku), beku_contoh=beku[:6], loncat_terang=loncat, subtitle=len(lay))
    gagal = [m for bad, m in ((hasil["frame"] != NF, "jumlah frame"), (hasil["ukuran"] != "1080x1920" or hasil["fps"] != "24/1", "ukuran/fps"), (tp > -1.5, "puncak suara"), (abs(I+15) > .5, "kenyaringan"), (abs(s/8) > 10, "geser audio"), (hasil["sinkron_mulut"] < .55, "sinkron mulut"), (abs(hasil["durasi_video"]-hasil["durasi_audio"]) > .1, "durasi"), (gelap, "frame gelap")) if bad]
    hasil["gagal"] = gagal; (P/"cek/hasil_hd.json").write_text(json.dumps(hasil, indent=1)); lembar([1+int(i*(NF-1)/47) for i in range(48)], lay, P/"cek/lembar_hd.jpg"); print(f"[SELESAI] {json.dumps(hasil)}")
    if gagal: raise SystemExit("Error: gagal "+", ".join(gagal))
if __name__ == "__main__": main()
