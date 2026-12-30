#!/usr/bin/env python3
"""TAHAP D · header mikro + subtitel dwibahasa + audio dalam 1 pass ffmpeg (tanpa Swift).
Perluasan dari Studio/Alat/mux_subtitles_ffmpeg.py (helper-nya dipakai ulang, berkas aslinya tidak diubah)."""
import argparse, json, re, subprocess, sys, tempfile, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.dont_write_bytecode = True
NN = sys.argv.pop(1); HERE = Path(__file__).resolve().parents[1]/f"Part-{NN}/Audio"; PART = HERE.parent; ROOT = HERE.parents[3]; sys.path.insert(0, str(ROOT/"Studio/Alat"))
from mux_subtitles_ffmpeg import find_ffmpeg, find_font, measure_mp4_loudness
W, MAXW, Y_SUB, Y_HEAD = 1080, 900, 1300, 190; GOLD, WHITE, EN = (255,214,70,255), (255,255,255,255), (220,228,240,255)
BOLD = find_font(); ITAL = "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"
def F(p, s): return ImageFont.truetype(p, s)
def tokens(row, gold):
    """'[rumah ibunya]. x' -> [(potongan, emas)], status [ ] berlanjut antarbaris"""
    out = []
    for part in re.split(r"([\[\]])", row):
        if part == "[": gold = True
        elif part == "]": gold = False
        elif part: out.append((part, gold))
    return out, gold
def draw_row(sd, td, x, y, toks, f, sw):
    for t, g in toks:
        sd.text((x+2, y+4), t, font=f, fill=(0,0,0,200), stroke_width=sw+1, stroke_fill=(0,0,0,200)); td.text((x, y), t, font=f, fill=g, stroke_width=sw, stroke_fill=(0,0,0,235)); x += f.getlength(t)
def sub_png(out, sub_id, sub_en):
    wid = lambda t, f: sum(f.getlength(a) for a, _ in t)
    def parse(rs):
        g = False; out = []
        for r in rs: t, g = tokens(r.strip(), g); out.append(t)
        return out
    rows, size = parse(sub_id.split("/")), 48
    while size > 43 and max(wid(t, F(BOLD, size)) for t in rows) > MAXW: size -= 1
    if max(wid(t, F(BOLD, size)) for t in rows) > MAXW:   # jeda "/" terlalu lebar -> 3 baris seimbang, huruf tetap besar
        ws = sub_id.replace("/", " ").split(); n = len(ws); fb = F(BOLD, 46); pl = lambda i, j: fb.getlength(re.sub(r"[\[\]]", "", " ".join(ws[i:j])))
        i, j = min(((i, j) for i in range(1, n-1) for j in range(i+1, n)), key=lambda q: max(pl(0, q[0]), pl(*q), pl(q[1], n))); rows = parse([" ".join(ws[:i]), " ".join(ws[i:j]), " ".join(ws[j:])]); size = 46
        while max(wid(t, F(BOLD, size)) for t in rows) > MAXW: size -= 1
    f = F(BOLD, size); fe = F(ITAL, 31); en = [""]
    for w in sub_en.split():
        if fe.getlength((en[-1]+" "+w).strip()) > MAXW*.90: en.append("")
        en[-1] = (en[-1]+" "+w).strip()
    if len(en) == 2:   # seimbangkan dua baris
        ws = sub_en.split(); k = min(range(1, len(ws)), key=lambda k: abs(fe.getlength(" ".join(ws[:k]))-fe.getlength(" ".join(ws[k:])))); en = [" ".join(ws[:k]), " ".join(ws[k:])]
    H = 340; S, T = Image.new("RGBA", (W, H)), Image.new("RGBA", (W, H)); sd, td = ImageDraw.Draw(S), ImageDraw.Draw(T); y = 20
    for t in rows: draw_row(sd, td, (W-wid(t, f))/2, y, [(a, GOLD if b else WHITE) for a, b in t], f, 3); y += int(size*1.30)
    y += 10
    for e in en: draw_row(sd, td, (W-fe.getlength(e))/2, y, [(e, EN)], fe, 2); y += 41
    Image.alpha_composite(S.filter(ImageFilter.GaussianBlur(5)), T).save(out); return size, len(en), max(wid(t, f) for t in rows), Y_SUB+y
def head_png(out, text):
    f = F(BOLD, 29); tr = 3.2; w = sum(f.getlength(c)+tr for c in text)-tr; pw, ph, k = int(w+68), 62, 3; im = Image.new("RGBA", (W, 90)); cap = Image.new("RGBA", (pw*k, ph*k)); d = ImageDraw.Draw(cap)
    d.rounded_rectangle((1*k, 1*k, (pw-1)*k, (ph-1)*k), ph*k//2, fill=(8,12,20,165), outline=(255,214,70,150), width=int(1.5*k)); im.alpha_composite(cap.resize((pw, ph), Image.LANCZOS), ((W-pw)//2, 14)); d = ImageDraw.Draw(im); x = (W-w)/2
    for c in text: d.text((x, 14+ph/2), c, font=f, fill=(244,240,228,255), anchor="lm"); x += f.getlength(c)+tr
    im.save(out)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--video", required=True); ap.add_argument("--out", required=True); a = ap.parse_args(); ff = find_ffmpeg(); T = json.loads((HERE/f"timeline_p{NN}.json").read_text()); tmp = Path(tempfile.mkdtemp(prefix="sb01_sub_")); L = []
    try:
        for i, h in enumerate(T["headers"]): p = tmp/f"h{i}.png"; head_png(p, h["text"]); L.append((p, Y_HEAD-45, h["start"], h["end"]))
        for l in T["lines"]:
            p = tmp/f"{l['id']}.png"; s, n, w, yb = sub_png(p, l["sub_id"], l["sub_en"]); L.append((p, Y_SUB, l["start"], l["end"])); print(f"{l['id']} font={s} lebar={w:.0f} barisEN={n} dasarY={yb}")
            assert w <= MAXW and yb <= 1640, l["id"]
        cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-i", a.video, "-i", str(HERE/f"SB01_P{NN}_master.wav")]; fc = []; prev = "[0:v]"
        for p, *_ in L: cmd += ["-i", str(p)]
        for i, (_, y, s, e) in enumerate(L): nx = "[vout]" if i == len(L)-1 else f"[v{i}]"; fc.append(f"{prev}[{i+2}:v]overlay=0:{y}:enable='gte(t,{s:.3f})*lt(t,{e:.3f})'{nx}"); prev = nx
        cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "1:a:0", "-c:v", "h264_videotoolbox", "-profile:v", "high", "-q:v", "76", "-allow_sw", "0", "-pix_fmt", "yuv420p", "-r", "24", "-af", "alimiter=limit=0.835:attack=1:release=40:level=disabled", "-c:a", "aac_at", "-b:a", "320k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", "-map_metadata", "-1", a.out]; subprocess.check_call(cmd)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    lufs, tp = measure_mp4_loudness(ff, Path(a.out)); print(f"[GERBANG MP4] {lufs} LUFS | TP {tp} dBTP (batas -1.5)")
    if tp is None or tp > -1.5: raise SystemExit("GAGAL true peak")
if __name__ == "__main__": main()
