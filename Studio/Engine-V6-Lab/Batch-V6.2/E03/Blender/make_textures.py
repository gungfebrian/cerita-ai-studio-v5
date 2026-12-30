"""Tekstur orisinal Ep3 (PIL): sarung kotak-kotak, layar HP retak, plang kosan, plester demam."""
import math, random; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont, ImageFilter
T = Path(__file__).resolve().parent/"tex"; T.mkdir(exist_ok=True); FB = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"; F = lambda s: ImageFont.truetype(FB, s); rn = random.Random(7)
# sarung
n = 1024; im = Image.new("RGB", (n, n), (112, 24, 34)); o = Image.new("RGBA", (n, n), (0,0,0,0)); d = ImageDraw.Draw(o)
for k in range(8):
    x = k*128
    for a, w, c in ((8, 46, (18,34,74,150)), (66, 8, (236,206,120,210)), (84, 18, (240,236,222,120)), (112, 5, (20,20,26,200))): d.rectangle((x+a, 0, x+a+w, n), fill=c); o2 = Image.new("RGBA", (n, n), (0,0,0,0)); ImageDraw.Draw(o2).rectangle((0, x+a, n, x+a+w), fill=c); o.alpha_composite(o2)
im.paste(o, (0, 0), o); im.save(T/"sarung.png")
# layar retak
W, H = 560, 1100; im = Image.new("RGB", (W, H), (10,14,30)); d = ImageDraw.Draw(im)
for y in range(H): d.line((0, y, W, y), fill=(int(24+70*y/H), int(18+18*y/H), int(70+60*(1-y/H))))
d.text((W/2, 190), "15.04", font=F(150), fill=(240,240,250), anchor="mm"); d.text((W/2, 300), "Baterai 4%", font=F(48), fill=(255,120,90), anchor="mm"); d.rounded_rectangle((40, 400, W-40, 620), 36, fill=(250,250,252)); d.text((76, 440), "TANAH", font=F(60), fill=(150,30,30)); d.text((76, 525), "panggilan masuk", font=F(46), fill=(70,70,80))
c = (390, 760)
for i in range(17):
    a = i*math.tau/17+rn.uniform(-.15,.15); x, y = c; 
    for k in range(9): nx, ny = x+math.cos(a)*rn.uniform(50,100), y+math.sin(a)*rn.uniform(50,100); d.line((x, y, nx, ny), fill=(235,240,250), width=rn.choice((2,3,5))); x, y = nx, ny; a += rn.uniform(-.28,.28)
for r in (46, 96, 170): d.polygon([(c[0]+math.cos(j*.5)*r*rn.uniform(.8,1.2), c[1]+math.sin(j*.5)*r*rn.uniform(.8,1.2)) for j in range(13)], outline=(225,232,245))
im.save(T/"layar_retak.png")
# plang kos
im = Image.new("RGB", (1024, 640), (238,232,212)); d = ImageDraw.Draw(im); d.rounded_rectangle((18, 18, 1006, 622), 30, outline=(150,30,30), width=14); d.text((512, 150), "KOSAN", font=F(150), fill=(150,30,30), anchor="mm"); d.text((512, 330), "PAK HAJI", font=F(140), fill=(28,60,110), anchor="mm"); d.text((512, 505), "nunggak? tanahnya nelpon", font=F(62), fill=(50,50,55), anchor="mm")
for _ in range(900): x, y = rn.randrange(1024), rn.randrange(640); r = rn.randrange(1, 6); d.ellipse((x, y, x+r, y+r), fill=(190+rn.randrange(30),175+rn.randrange(30),140+rn.randrange(30)))
im.filter(ImageFilter.GaussianBlur(.8)).save(T/"plang.png")
# plester
im = Image.new("RGB", (700, 300), (70,160,225)); d = ImageDraw.Draw(im)
for y in range(0, 300, 30): [d.ellipse((x+(15 if (y//30) % 2 else 0), y, x+7+(15 if (y//30) % 2 else 0), y+7), fill=(120,195,245)) for x in range(0, 700, 30)]
d.text((350, 150), "39,4°C", font=F(150), fill=(250,252,255), anchor="mm", stroke_width=4, stroke_fill=(30,95,165)); im.save(T/"plester.png")
# KTP angin (parodi, bukan dokumen asli)
im = Image.new("RGB", (860, 540), (150,205,235)); d = ImageDraw.Draw(im); d.rounded_rectangle((10, 10, 850, 530), 30, outline=(255,255,255), width=8); d.text((430, 70), "KARTU TANDA ANGIN", font=F(56), fill=(20,50,100), anchor="mm")
for i, s in enumerate(("Nama: ANGIN", "Kerja: niup", "Status: bahagia")): d.text((50, 160+95*i), s, font=F(54), fill=(25,30,45))
d.rounded_rectangle((600, 150, 810, 420), 14, fill=(240,90,80)); d.ellipse((640, 190, 770, 320), outline=(255,255,255), width=12); [d.line((705, 255, 705+58*math.cos(a), 255+58*math.sin(a)), fill=(255,255,255), width=16) for a in (0,2.09,4.19)]; d.arc((655, 330, 755, 390), 10, 170, fill=(255,255,255), width=10); im.save(T/"ktp.png")
