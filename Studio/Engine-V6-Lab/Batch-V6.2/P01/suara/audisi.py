"""Halaman pilihan suara. Satu berkas HTML mandiri, tanpa musik, semua klip disamakan kerasnya. Jalankan dengan python venv suara."""
import base64, io, json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
D = Path(__file__).resolve().parent; LAB = D.parents[2]; A = LAB.parents[1]/"Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-01/Audio"; U = json.loads((D/"ukur.json").read_text())
T = lambda n: D/f"take/{n}.wav"
BAGIAN = [("Bagas", "Si si tivi depan sudah beres sejak bulan lalu, Yah. Besok pagi biar Bagas yang bujuk Damar pelan-pelan.", [
  ("Lama", "yang kamu bilang jelek", LAB/"Batch-V6.1/P01/L12.wav"), ("A", "dipakai di pilot sekarang", T("bagas_ardi_s7")), ("B", "tempo lebih pelan", T("bagas_ardi_s19")), ("C", "nada mengikuti contoh suara", T("bagas_ardi_lanjut_s7")), ("D", "kalimat lebih lisan: “udah beres dari bulan lalu… biar Bagas aja yang bujuk Damar. Pelan-pelan.”", T("bagas_lisan_s31"))]),
 ("Narator", "Itu Bagas, sepupu yang paling keras menangis sambil memeluk bahu Damar di pemakaman ayahnya.", [
  ("Lama", "masih dipakai di pilot", A/"clips/L11.wav"), ("A", "contoh suara Indonesia", T("narator_ardi_s7")), ("B", "nada mengikuti contoh suara", T("narator_ardi_lanjut_s7"))])]
def data(f):
    x, sr = sf.read(str(f)); x = x if x.ndim == 1 else x.mean(1); x = x*.10/np.sqrt((x[np.abs(x) > .01]**2).mean()); x *= min(1, .9/np.abs(x).max()); b = io.BytesIO(); sf.write(b, resample_poly(x, 1, 2), sr//2, format="WAV", subtype="PCM_16"); return "data:audio/wav;base64,"+base64.b64encode(b.getvalue()).decode()
h = "".join(f"<section><h2>{n}</h2><p class=q>{q}</p>"+"".join(f"<div><b>{a}</b><span>{c}</span><audio controls preload=none src='{data(f)}'></audio></div>" for a, c, f in v)+"</section>" for n, q, v in BAGIAN)
(D/"PILIH-SUARA.html").write_text("""<!doctype html><html lang=id><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Pilih suara Part 01</title><style>
body{font:17px/1.5 -apple-system,sans-serif;max-width:680px;margin:32px auto;padding:0 20px;color:#1d232b;background:#fff}h1{font-size:26px}h2{margin:32px 0 0}.q{color:#56616e;margin:4px 0 12px}div{display:grid;grid-template-columns:64px 1fr;gap:2px 12px;padding:12px 0;border-top:1px solid #d9dee4}audio{grid-column:1/-1;width:100%}span{color:#56616e}
@media(prefers-color-scheme:dark){body{background:#14181d;color:#eef1f4}.q,span{color:#a7b1bc}div{border-color:#333b45}}</style><h1>Pilih suara Part 01</h1><p>Tanpa musik, keras suaranya disamakan. Balas dengan huruf, misalnya “Bagas B, narator lama”.</p>"""+h+"""<script>const a=[...document.querySelectorAll('audio')];a.forEach(x=>x.onplay=()=>a.forEach(y=>y!==x&&y.pause()))</script></html>""")
print("[SELESAI]", D/"PILIH-SUARA.html")
