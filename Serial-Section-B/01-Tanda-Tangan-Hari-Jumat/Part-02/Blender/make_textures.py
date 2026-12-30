"""Tekstur Part 2: nisan, chat 'Ayah', label map, halaman pasal, kemasan. Semua fiktif, tanpa logo/instansi asli."""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
T = Path(__file__).resolve().parent/"tex"; T.mkdir(exist_ok=True); S = "/System/Library/Fonts/Supplemental/"; F = lambda n, s: ImageFont.truetype(S+n, s); AB, AR, GB, GR = "Arial Bold.ttf", "Arial.ttf", "Georgia Bold.ttf", "Georgia.ttf"
def nisan():
    im = Image.new("RGB", (900, 700), (120, 84, 54)); d = ImageDraw.Draw(im); r = random.Random(2)
    for i in range(260): y = r.random()*700; d.line([(x, y+6*math.sin(x*.011+i)+3*math.sin(x*.05+i*2)) for x in range(0, 901, 20)], fill=tuple(int(c*r.uniform(.72, 1.12)) for c in (120, 84, 54)), width=r.randint(1, 4))
    def t(y, s, f, z): d.text((452, y+4), s, font=F(f, z), fill=(50, 32, 20), anchor="ma"); d.text((450, y), s, font=F(f, z), fill=(244, 236, 214), anchor="ma")
    t(60, "ALM.", GB, 130); t(230, "WIRYO", GB, 205); t(500, "pendiri garasi", GR, 74); im.save(T/"nisan.png")
def bubble(d, x0, y0, x1, y1, c): d.rounded_rectangle((x0, y0, x1, y1), 34, fill=c)
def chat(name, typed, sent):
    W, H = 620, 1180; im = Image.new("RGB", (W, H), (232, 238, 240)); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 190), fill=(28, 74, 120)); d.ellipse((34, 58, 134, 158), fill=(236, 214, 180)); d.ellipse((66, 74, 102, 110), fill=(120, 84, 60)); d.pieslice((52, 108, 116, 172), 180, 360, fill=(120, 84, 60)); d.text((160, 50), "Ayah", font=F(AB, 84), fill=(255, 255, 255))
    bubble(d, 24, 230, 520, 440, (255, 255, 255)); d.text((52, 250), "Buku kasnya", font=F(AB, 62), fill=(24, 30, 38)); d.text((52, 334), "masih ada?", font=F(AB, 62), fill=(24, 30, 38))
    if sent: bubble(d, 150, 480, 596, 700, (176, 232, 178)); d.text((182, 498), "Aman,", font=F(AB, 76), fill=(16, 40, 22)); d.text((182, 592), "bukti kosong", font=F(AB, 62), fill=(16, 40, 22))
    d.rounded_rectangle((20, 740, 500, 850), 50, fill=(255, 255, 255)); d.ellipse((514, 740, 604, 850), fill=(30, 130, 90)); d.polygon([(542, 770), (586, 795), (542, 820)], fill=(255, 255, 255))
    if typed: d.text((44, 768), typed, font=F(AB, 46), fill=(20, 24, 30))
    d.rectangle((0, 880, W, H), fill=(206, 212, 220))
    for r_, n in enumerate((10, 9, 8, 6)):
        for i in range(n): w = W/n; d.rounded_rectangle((i*w+5, 892+r_*72, (i+1)*w-5, 892+r_*72+60), 9, fill=(255, 255, 255))
    im.save(T/f"{name}.png")
def label(name, l1, l2, bg, fg):
    im = Image.new("RGB", (900, 420), bg); d = ImageDraw.Draw(im); d.rectangle((14, 14, 885, 405), outline=fg, width=8); d.text((450, 80), l1, font=F(AB, 122), fill=fg, anchor="ma"); d.text((450, 245), l2, font=F(AB, 84), fill=fg, anchor="ma"); im.save(T/f"{name}.png")
def pasal():
    r = random.Random(4); W, H = 1000, 1400; im = Image.new("RGB", (W, H), (246, 243, 234)); d = ImageDraw.Draw(im); d.text((W/2, 60), "AKTA CV", font=F(GB, 110), fill=(20, 20, 28), anchor="ma"); d.text((W/2, 190), "halaman 4", font=F(GR, 58), fill=(120, 30, 26), anchor="ma"); d.line((90, 280, 910, 280), fill=(30, 30, 40), width=5)
    def ln(y, n):
        for i in range(n): d.rectangle((90, y+i*36, 910-(r.random()*200 if i % 4 == 3 else r.random()*20), y+i*36+10), fill=(84, 84, 92))
    ln(320, 5); d.rectangle((60, 530, 940, 930), fill=(255, 226, 92)); d.text((W/2, 556), "Pengurus penuh", font=F(GB, 88), fill=(20, 20, 28), anchor="ma"); d.text((W/2, 670), "menanggung utang", font=F(GB, 88), fill=(20, 20, 28), anchor="ma"); d.text((W/2, 786), "sampai rumahnya", font=F(GB, 92), fill=(150, 20, 16), anchor="ma"); ln(980, 9); im.save(T/"pasal.png")
def foto():
    im = Image.new("RGB", (500, 640), (112, 128, 134)); d = ImageDraw.Draw(im); d.ellipse((130, 120, 370, 400), fill=(156, 112, 84)); d.pieslice((120, 96, 380, 330), 180, 360, fill=(70, 68, 70)); d.pieslice((50, 390, 450, 900), 180, 360, fill=(52, 70, 66)); d.ellipse((196, 246, 216, 270), fill=(20, 16, 16)); d.ellipse((284, 246, 304, 270), fill=(20, 16, 16)); d.arc((210, 290, 290, 350), 20, 160, fill=(70, 34, 28), width=7); im.filter(ImageFilter.GaussianBlur(1.6)).save(T/"foto.png")
def bengkel():
    im = Image.new("RGB", (1100, 300), (206, 176, 60)); d = ImageDraw.Draw(im); d.text((550, 40), "BENGKEL HENDRA", font=F(AB, 116), fill=(36, 30, 26), anchor="ma"); d.text((550, 180), "servis rem & mesin diesel", font=F(AB, 66), fill=(130, 28, 22), anchor="ma"); im.save(T/"bengkel.png")
def toples(): im = Image.new("RGB", (500, 260), (214, 60, 40)); d = ImageDraw.Draw(im); d.text((250, 60), "KERUPUK", font=F(AB, 92), fill=(255, 236, 190), anchor="ma"); im.save(T/"toples.png")
nisan(); chat("chat0", "", False); chat("chat1", "Aman", False); chat("chat2", "Aman, bukti", False); chat("chat3", "Aman, bukti kosong", False); chat("chat4", "", True); label("map_biru", "AKTA DAMAI", "salinan notaris", (232, 238, 244), (20, 54, 104)); label("map_merah", "AKTA PENUH", "CV + semua utang", (246, 232, 222), (130, 26, 18)); pasal(); foto(); bengkel(); toples(); print("tekstur P02 OK")
