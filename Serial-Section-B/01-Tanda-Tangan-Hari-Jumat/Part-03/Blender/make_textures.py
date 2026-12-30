"""Tekstur Part 3: plang pos, pagar kawat, rekaman HP tiang, surat merah, kartu materai, bungkus kopi. Semua fiktif, tanpa merek/instansi asli."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
T = Path(__file__).resolve().parent/"tex"; T.mkdir(exist_ok=True); S = "/System/Library/Fonts/Supplemental/"; F = lambda n, s: ImageFont.truetype(S+n, s); AB, AR, GB, GR, CB = "Arial Bold.ttf", "Arial.ttf", "Georgia Bold.ttf", "Georgia.ttf", "Courier New Bold.ttf"
def plang(name, L, wh, bg, cols, sizes):
    im = Image.new("RGB", wh, bg); d = ImageDraw.Draw(im); y = (wh[1]-sum(s*1.18 for s in sizes))/2
    for l, c, s in zip(L, cols, sizes): d.text((wh[0]/2, y), l, font=F(AB, s), fill=c, anchor="ma"); y += s*1.18
    d.rectangle((10, 10, wh[0]-11, wh[1]-11), outline=cols[0], width=8); r = random.Random(1)
    for i in range(70): x, y = r.random()*wh[0], r.random()*wh[1]; d.ellipse((x, y, x+r.random()*9, y+r.random()*5), fill=tuple(int(q*.6) for q in bg))
    im.save(T/f"{name}.png")
def kawat():
    N = 512; im = Image.new("RGBA", (N, N), (150, 158, 160, 0)); d = ImageDraw.Draw(im); g = N//4
    for i in range(-5, 10):
        for a, b in (((i*g, 0), (i*g+N, N)), ((i*g, N), (i*g+N, 0))): d.line((a, b), fill=(150, 158, 160, 255), width=9)
    im.save(T/"kawat.png")
def rekaman():   # layar HP tiang: jalur belakang garasi, 23:14, mobil hitam lampu jauh + motor
    W, H = 620, 1180; im = Image.new("RGB", (W, H), (16, 22, 28)); d = ImageDraw.Draw(im); d.polygon([(0, 1180), (620, 1180), (420, 420), (240, 420)], fill=(38, 44, 50)); d.rectangle((0, 180, 250, 470), fill=(26, 34, 38)); d.rectangle((410, 160, 620, 480), fill=(30, 36, 40)); d.rounded_rectangle((150, 520, 470, 800), 40, fill=(4, 5, 8)); d.rounded_rectangle((195, 470, 425, 600), 30, fill=(10, 14, 20))
    g = Image.new("RGB", (W, H)); q = ImageDraw.Draw(g)
    for x in (195, 425): q.ellipse((x-95, 575, x+95, 765), fill=(255, 240, 205))
    im = Image.fromarray(__import__("numpy").clip(__import__("numpy").asarray(im).astype(int)+__import__("numpy").asarray(g.filter(ImageFilter.GaussianBlur(34))).astype(int), 0, 255).astype("uint8")); d = ImageDraw.Draw(im)
    for x in (195, 425): d.ellipse((x-34, 636, x+34, 704), fill=(255, 252, 238))
    d.rectangle((222, 722, 398, 784), fill=(16, 16, 18), outline=(230, 230, 226), width=4); d.text((310, 728), "W 1417 AR", font=F(AB, 34), fill=(245, 245, 240), anchor="ma"); d.rectangle((0, 0, W, 150), fill=(8, 10, 14)); d.text((34, 20), "23:14", font=F(AB, 116), fill=(255, 226, 120)); d.ellipse((520, 52, 566, 98), fill=(230, 30, 24)); d.text((34, 1040), "PINTU BELAKANG", font=F(AB, 58), fill=(235, 240, 240)); im.save(T/"rekaman.png")
def surat():
    r = random.Random(6); W, H = 1000, 1400; im = Image.new("RGB", (W, H), (248, 244, 236)); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 210), fill=(156, 24, 20)); d.text((W/2, 46), "PENAGIHAN", font=F(GB, 122), fill=(255, 245, 235), anchor="ma"); d.text((W/2, 260), "Rp 1,4 MILIAR", font=F(GB, 118), fill=(24, 24, 30), anchor="ma"); d.text((W/2, 430), "penanggung jawab:", font=F(GR, 56), fill=(70, 70, 78), anchor="ma"); d.rectangle((70, 515, 930, 670), fill=(255, 226, 92)); d.text((W/2, 535), "ARIS WIJAYA", font=F(GB, 108), fill=(150, 20, 16), anchor="ma")
    for i in range(15): d.rectangle((90, 740+i*38, 910-(r.random()*220 if i % 5 == 4 else r.random()*20), 750+i*38), fill=(84, 84, 92))
    im.save(T/"surat.png")
def amplop(): im = Image.new("RGB", (1000, 640), (168, 26, 22)); d = ImageDraw.Draw(im); d.line((0, 0, 500, 330, 1000, 0), fill=(116, 14, 12), width=8); d.rectangle((90, 360, 910, 580), fill=(250, 244, 232)); d.text((500, 372), "ARIS WIJAYA", font=F(AB, 104), fill=(24, 24, 30), anchor="ma"); d.text((500, 490), "SURAT PENAGIHAN", font=F(AB, 62), fill=(150, 20, 16), anchor="ma"); im.save(T/"amplop.png")
def hp_bagas(): im = Image.new("RGB", (620, 1180), (18, 60, 52)); d = ImageDraw.Draw(im); d.ellipse((190, 210, 430, 450), fill=(236, 214, 180)); d.ellipse((262, 252, 358, 348), fill=(110, 78, 58)); d.pieslice((230, 350, 390, 510), 180, 360, fill=(110, 78, 58)); d.text((310, 500), "Bagas", font=F(AB, 130), fill=(255, 255, 255), anchor="ma"); d.text((310, 670), "memanggil", font=F(AR, 66), fill=(190, 226, 214), anchor="ma"); d.ellipse((90, 880, 250, 1040), fill=(214, 40, 34)); d.ellipse((370, 880, 530, 1040), fill=(40, 180, 90)); im.save(T/"hp_bagas.png")
def halaman(n): r = random.Random(n); W, H = 700, 990; im = Image.new("RGB", (W, H), (248, 246, 240)); d = ImageDraw.Draw(im); d.text((W/2, 40), "AKTA CV", font=F(GB, 70), fill=(24, 24, 30), anchor="ma"); [d.rectangle((60, 150+i*34, 640-r.random()*(120 if i % 5 == 4 else 16), 158+i*34), fill=(96, 96, 104)) for i in range(20)]; d.text((W/2, 870), f"hal. {n}", font=F(GB, 72), fill=(150, 24, 20), anchor="ma"); im.save(T/f"hal{n}.png")
plang("pos", ["POS KOPI", "24 JAM"], (900, 460), (214, 176, 58), [(120, 24, 18), (28, 40, 60)], [170, 150]); plang("tambal", ["TAMBAL", "BAN"], (640, 460), (232, 228, 214), [(170, 26, 20), (170, 26, 20)], [140, 170]); kawat(); rekaman(); surat(); amplop(); hp_bagas(); [halaman(i) for i in (1, 2, 3)]; print("tekstur P03 OK")
