# ASEP · Episode 2 — "Juru Parkir Semesta"

**Status:** naskah terkunci · 54,3 detik · 1080×1920 · 24 fps · 1304 frame
**Premis:** di Indonesia, juru parkir muncul di mana saja. Di sini mereka menagih Bulan. Yang mengalahkan mereka cuma satu kalimat: "Karcisnya mana, Bang?"

| Waktu | Babak | Gambar | Dialog |
|---|---|---|---|
| 0:00 | Hook | Asep tidur di atap. PRIT! Juru parkir muncul dari balik dipan | **Parkir:** "Dipannya parkir, Bang. Lima ribu." |
| 0:03 | Eskalasi 1 | Dedi di depan INDOAPRIL (toko fiktif), papan PARKIR GRATIS | **Dedi:** "Lah, tulisannya parkir gratis!" · **Parkir:** "Itu tokonya. Motornya, sepuluh ribu." |
| 0:10 | Eskalasi 2 | Kabur naik motor B 4 YAR; juru parkir dari tong sampah dan balik tiang | **Dedi:** "Cuma numpang lewat!" · "Lewat, dua puluh ribu." · "Napas, lima puluh ribu." |
| 0:16 | Senyap 1 | Dedi menahan napas, pipi menggembung | |
| 0:18 | Eskalasi 3 | Bos Parkir setinggi gedung menagih Bulan | **Bos:** "Woy, Bulan! Parkir dari zaman dinosaurus, belum bayar!" · "Asep! Tidur delapan jam. Delapan miliar!" |
| 0:29 | Senyap 2 + twist | Asep buka satu mata; semua juru parkir menepuk saku | **Asep:** "Karcisnya mana, Bang?" · **Bos:** "Ketinggalan di rumah." · **Asep:** "Nggak ada karcis, berarti gratis." |
| 0:38 | Klimaks | Asep memarkirkan Bos mundur sampai jatuh dari tepi kota | **Asep:** "Mundur, Bang. Terus. Terus." |
| 0:43 | Senyap 3 | Bos oleng, jatuh, BUM, hujan koin | **Asep:** "Nah, stop." |
| 0:47 | Punchline | Bos kembali kecil dan diplester, merapikan bantal | **Bos:** "Kanan dikit bantalnya. Nah, pas." · "Dua ribu aja, Bang." |
| 0:53 | Loop | Asep melotot, Bos kabur, kembali persis ke frame 0 → PRIT! | |

**Properti tanam-petik:** papan "TANPA KARCIS = GRATIS" sudah terlihat sejak frame 0, di atas zona subtitle.

## Produksi ulang
1. Suara: `Audio/voices_ep2.py` → `Audio/score_takes.py` → `Audio/run.sh`
2. Gambar: `Blender/render_ep2.py -- --mode range --frames 0-1304 --out <folder>` lewat `render_guard.py` (bisa dilanjutkan bila terputus)
3. Subtitle, MP4, QC: `Blender/finalize_ep2.sh <folder frame> <folder kerja>` (memakai `Studio/Alat/mux_subtitles_ffmpeg.py`)
