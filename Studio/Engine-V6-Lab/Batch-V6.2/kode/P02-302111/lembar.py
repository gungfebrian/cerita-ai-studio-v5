"""Lembar still: lembar.py keluaran.jpg lebar gambar..."""
import sys; from PIL import Image, ImageDraw
o, w, F = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; h = w*16//9; n = min(len(F), 1600//w or 1); s = Image.new("RGB", (n*(w+6), -(-len(F)//n)*(h+16)), "#222")
for i, f in enumerate(F): s.paste(Image.open(f).convert("RGB").resize((w, h)), (i % n*(w+6), i//n*(h+16))); ImageDraw.Draw(s).text((i % n*(w+6)+4, i//n*(h+16)+h+2), f.split("/")[-1][:-4], fill="white")
s.save(o, quality=90)
