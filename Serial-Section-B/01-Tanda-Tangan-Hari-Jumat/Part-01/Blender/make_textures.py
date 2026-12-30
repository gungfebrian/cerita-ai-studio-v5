"""Tekstur layar e-Faktur, akta, slip transfer, surat sita, batik (Pillow). Fiktif: tanpa logo/instansi asli."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
T = Path(__file__).resolve().parent/"tex"; T.mkdir(exist_ok=True); S = "/System/Library/Fonts/Supplemental/"
F = lambda n, s: ImageFont.truetype(S+n, s); AB, AR, GB, GR, CB = "Arial Bold.ttf", "Arial.ttf", "Georgia Bold.ttf", "Georgia.ttf", "Courier New Bold.ttf"
def screen():
    W, H = 1600, 1000; im = Image.new("RGB", (W, H), (7, 22, 34)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 104), fill=(12, 58, 86)); d.text((40, 22), "e-Faktur", font=F(AB, 60), fill=(235, 250, 255)); d.text((1560, 34), "CV WIRYO JAYA TRANS", font=F(AB, 38), fill=(150, 215, 240), anchor="ra")
    d.text((40, 130), "FAKTUR PAJAK MASUKAN  ·  SOLAR", font=F(AB, 42), fill=(120, 200, 230))
    d.text((40, 205), "Rp 1,4 Miliar", font=F(AB, 190), fill=(255, 226, 120))
    d.line((40, 430, 1560, 430), fill=(40, 110, 140), width=4)
    d.text((40, 455), "REKENING VENDOR SOLAR", font=F(AB, 42), fill=(140, 205, 230))
    d.rounded_rectangle((32, 512, 1568, 670), 18, fill=(120, 28, 24)); d.text((60, 530), "0417", font=F(CB, 140), fill=(255, 235, 120)); d.text((430, 530), "-88-201556", font=F(CB, 140), fill=(255, 250, 245))
    d.text((40, 705), "pemilik penarikan: ARIS WIJAYA", font=F(AB, 42), fill=(140, 205, 230))
    d.rounded_rectangle((32, 762, 1568, 920), 18, fill=(16, 74, 100)); d.text((60, 780), "0417", font=F(CB, 140), fill=(255, 235, 120)); d.text((430, 780), "-12-660943", font=F(CB, 140), fill=(230, 246, 255))
    d.text((1560, 940), "kode cabang sama", font=F(AB, 40), fill=(255, 210, 110), anchor="ra"); im.save(T/"layar.png")
def lines(d, x0, x1, y, n, g, rnd, c=(70, 70, 78), h=9):
    for i in range(n): d.rectangle((x0, y+i*g, x1-(rnd.random()*160 if i % 4 == 3 else rnd.random()*18), y+i*g+h), fill=c)
def akta(name, sign, page):
    r = random.Random(page); W, H = 1000, 1400; im = Image.new("RGB", (W, H), (244, 241, 232)); d = ImageDraw.Draw(im)
    d.text((W/2, 70), "AKTA PENGALIHAN", font=F(GB, 78), fill=(20, 20, 28), anchor="ma"); d.text((W/2, 165), "CV WIRYO JAYA TRANS", font=F(GB, 52), fill=(20, 20, 28), anchor="ma"); d.line((90, 245, 910, 245), fill=(30, 30, 40), width=5)
    lines(d, 90, 910, 290, 17, 34, r); d.text((90, 905), "Pihak Pertama", font=F(GR, 38), fill=(30, 30, 40)); d.text((600, 905), "Pihak Kedua", font=F(GR, 38), fill=(30, 30, 40))
    d.rectangle((560, 965, 760, 1130), fill=(196, 84, 72), outline=(120, 40, 36), width=6); d.text((660, 985), "METERAI", font=F(AB, 34), fill=(255, 235, 215), anchor="ma"); d.text((660, 1035), "10000", font=F(AB, 54), fill=(255, 235, 215), anchor="ma")
    d.line((90, 1190, 400, 1190), fill=(30, 30, 40), width=4); d.line((560, 1190, 910, 1190), fill=(30, 30, 40), width=4); d.text((90, 1205), "Damar", font=F(GR, 40), fill=(30, 30, 40)); d.text((600, 1205), "Aris Wijaya", font=F(GR, 40), fill=(30, 30, 40)); d.text((W/2, 1320), f"halaman {page}", font=F(GR, 34), fill=(90, 90, 100), anchor="ma")
    def ttd(x, y, s, seed):
        q = random.Random(seed); p = [(x+i*s*2.6+math.sin(i*1.1)*s*4, y+math.sin(i*.93+q.random())*s*(14-i*.25)-i*.7*s*.2) for i in range(36)]; d.line(p, fill=(18, 40, 130), width=9, joint="curve")
    if sign >= 1: ttd(110, 1130, 2.6, 4)
    if sign >= 2: ttd(590, 1110, 3.0, 9)
    im.save(T/f"{name}.png")
def slip():
    r = random.Random(5); im = Image.new("RGB", (1000, 640), (236, 240, 232)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 1000, 110), fill=(24, 92, 84)); d.text((36, 22), "SLIP TRANSFER", font=F(AB, 66), fill=(240, 250, 245))
    d.text((40, 140), "Nama pemilik rekening", font=F(AR, 38), fill=(60, 66, 64)); d.text((40, 185), "ARIS WIJAYA", font=F(AB, 92), fill=(18, 22, 24)); d.text((40, 315), "No. rekening", font=F(AR, 38), fill=(60, 66, 64)); d.rounded_rectangle((28, 360, 340, 500), 16, fill=(250, 214, 60)); d.text((44, 372), "0417", font=F(CB, 118), fill=(150, 20, 16)); d.text((360, 372), "-12-660943", font=F(CB, 104), fill=(18, 22, 24)); lines(d, 40, 900, 540, 2, 40, r); im.save(T/"slip.png")
def sita():
    r = random.Random(8); im = Image.new("RGB", (1000, 1400), (243, 238, 226)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 1000, 190), fill=(142, 30, 26)); d.text((500, 40), "SURAT SITA", font=F(GB, 110), fill=(255, 244, 232), anchor="ma"); d.text((500, 240), "RUMAH TINGGAL", font=F(GB, 72), fill=(24, 24, 30), anchor="ma"); lines(d, 90, 910, 370, 20, 40, r); im.save(T/"sita.png")
def kertas(): r = random.Random(3); im = Image.new("RGB", (700, 990), (247, 246, 242)); im.save(T/"kertas.png")
def batik():  # kawung orisinal: empat kelopak + isen titik, bisa diubin
    N = 256; k = 4; im = Image.new("RGB", (N*k, N*k), (46, 16, 14)); d = ImageDraw.Draw(im); c = N*k/2; g = (196, 138, 70); g2 = (120, 62, 40)
    for ox in (0, 1):
        for oy in (0, 1):
            for a in range(4):
                p = []; th = math.pi/4+a*math.pi/2
                for i in range(41):
                    u = i/40*2*math.pi; x = 300+185*math.cos(u); y = 92*math.sin(u); p.append((c/1*(ox)+c/2+(x*math.cos(th)-y*math.sin(th))*.62, c*oy+c/2+(x*math.sin(th)+y*math.cos(th))*.62))
                d.polygon(p, fill=g2, outline=g); d.line(p, fill=g, width=11, joint="curve")
                x, y = c*ox+c/2+300*math.cos(th)*.62, c*oy+c/2+300*math.sin(th)*.62; d.ellipse((x-16, y-16, x+16, y+16), fill=g)
            x, y = c*ox+c/2, c*oy+c/2; d.ellipse((x-22, y-22, x+22, y+22), fill=g)
    im.filter(ImageFilter.GaussianBlur(1.2)).resize((512, 512), Image.LANCZOS).save(T/"batik.png")
def dinding(name, lines_, size, wh, bg, fg):
    im = Image.new("RGB", wh, bg); d = ImageDraw.Draw(im); y = wh[1]/2-size*1.2*len(lines_)/2
    for l in lines_: d.text((wh[0]/2, y), l, font=F(AB, size), fill=fg, anchor="ma"); y += size*1.2
    d.rectangle((8, 8, wh[0]-9, wh[1]-9), outline=fg, width=8); im.save(T/f"{name}.png")
def kalender():
    im = Image.new("RGB", (700, 980), (244, 240, 230)); d = ImageDraw.Draw(im); d.rectangle((0, 0, 700, 330), fill=(30, 86, 92)); d.text((350, 60), "WIRYO JAYA", font=F(AB, 84), fill=(250, 240, 210), anchor="ma"); d.text((350, 175), "EKSPEDISI", font=F(AB, 64), fill=(250, 200, 90), anchor="ma")
    for i in range(30): x, y = 60+(i % 7)*92, 400+(i//7)*112; d.text((x, y), str(i+1), font=F(AB, 54), fill=(190, 40, 34) if i % 7 == 6 else (40, 44, 50))
    im.save(T/"kalender.png")
screen(); akta("akta0", 0, 3); akta("akta1", 1, 3); akta("akta2", 2, 3); slip(); sita(); kertas(); batik(); dinding("truk", ["CV WIRYO JAYA TRANS"], 70, (1000, 220), (226, 222, 208), (150, 34, 26)); dinding("arsip", ["ARSIP PAJAK"], 90, (800, 200), (236, 230, 208), (24, 40, 60)); kalender(); print("tekstur OK")
