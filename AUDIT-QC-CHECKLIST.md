# AUDIT QC CHECKLIST — GERBANG CERITA + 3 GERBANG PRODUKSI STUDIO CERITA-AI (WORKFLOW V5)

**Aturan Mutlak:** Tidak ada episode yang boleh dinyatakan "SELESAI" atau dirilis sebelum lolos **Gerbang Cerita** (khususnya untuk Section B Serial Berkelanjutan) dan **SEMUA 3 Gerbang Produksi QC** di bawah ini.

---

## GERBANG 0 · AUDIT CERITA & ANTI-PLOT-HOLE (`RULES-CERITA-SERIAL.md`)
- [ ] **Kunci Akhir & Premis:** Kesan akhir (1 emosi) + kejadian terakhir + premis 1 kalimat sudah disetujui sebelum menulis dialog.
- [ ] **Hubungan Tokoh & Tes Aristoteles:** Maks 3–4 tokoh inti terikat 1 peristiwa masa lalu; tidak ada tokoh/adegan yang bisa dibuang tanpa merusak plot.
- [ ] **Sebab-Akibat (*Karena Itu / Tetapi*):** 0% transisi *"lalu"*; setiap episode Section B punya *Mini-Payoff* + *Re-Hook*.
- [ ] **Subteks & Ketegangan:** Penonton tahu bahaya sebelum tokoh utama sadar; 0% dialog eksposisi menjelaskan perasaan secara mentah.
- [ ] **Audit 5 Jenis *Plot Hole* + *Chekhov's Gun*:** Naskah cocok 100% dengan `STORY-FACTS.json` (Kontinuitas, Watak, Fakta Nyata, Mustahil, Alur/Properti Terpakai) + sudah dicek langsung oleh user.

---

## GERBANG 1 · AUDIT AUDIO & WHISPER (Sebelum Render Visual Penuh)
- [ ] **Skrip Ramah TTS:** 0% tanda elipsis `...` dan 0% kata ALL-CAPS di teks input TTS (jeda panjang dibuat dengan hening nyata di Python, penekanan diatur di `instruct`).
- [ ] **Whisper Auto-QC (`Studio/Alat/whisper_qc_and_words.py`):**
  - Semua klip `L01..Lnn.wav` lolos *word coverage* **`>= 0.85`** (0% kata terpotong, 0% halusinasi ekor).
  - File `word_timestamps.json` berhasil diekspor untuk *kinetic word highlight*.
- [ ] **Listen-Audit Akting Manusia:** 0% gagap, 0% intonasi naik "MC kuis" pada kalimat titik `.`, 0% suara robotik/artificial, napas alami terjaga (`trim -48 dB`, pad `115 ms`).
- [ ] **Kontras Energi & 3 *Vacuum Silence Drops*:** Musik dipotong hening total `0,25–0,45 dtk` tepat sebelum *one-liner* / *punchline* utama.
- [ ] **Mastering WAV:** Stereo `48 kHz`, Integrated Loudness **`-15.0 LUFS` (±0.5 LU)**, WAV True Peak **`≤ -1.0 dBTP`**.

---

## GERBANG 2 · AUDIT VISUAL 12-KEYFRAME (Sebelum Render Penuh Semua Shot)
Render & periksa visual *contact sheet* 12 keyframe yang mewakili seluruh babak:
- [ ] **0% Kolisi / *Clipping*:** Tangan/kepala/badan tidak menembus kasur, bantal, dinding, properti, atau terpotong tepi frame `1080×1920`.
- [ ] **Akting Karakter Sekunder Bermotivasi:** Karakter pendukung dilarang lari-lari tanpa tujuan — setiap shot wajib memakai pose/NLA bermotivasi (`Idle`, `DuckCover`, `PoleCling`, `KneelRelief`, `AweGasp`, dll.).
- [ ] **Kelopak Mata & Mulut 3D Sinkron 1:1:** Mata benar-benar tertutup saat tidur, terbuka ekspresif saat bereaksi, mulut 3D membuka sesuai `lipsync_*.csv` 24 fps.
- [ ] **Variasi Framing & Kamera Organik (`camera_rig_cinema.py`):**
  - Dilarang mengulang *framing* kamera identik 3× berturut-turut untuk aksi yang sama!
  - Wajib ada 2-lapis *handheld breathing*, *ease-out* (*Snap-and-Settle*), *foreground parallax*, dan *impact shake* eksponensial di momen tumbukan.
- [ ] **Keterbacaan Siluet & Properti (*Pelajaran Audit V4*):**
  - Semua properti *foreshadowing* penting berada **DI ATAS zona subtitel (`Y < 1280 px`)** — tidak tertutup teks!
  - Karakter/ancaman raksasa atau berwarna gelap memiliki *rim/backlight* kuat agar langsung terbaca dalam `< 0,5 detik`.
- [ ] **12 Pilar Film + EEVEE Raytracing / OptiX:** Warna natural (`AgX`), tidak kuning pekat/oversaturated, refleksi basah & *volumetric light* hidup, *ending* komedi langsung dipahami dalam 1 detik.

---

## GERBANG 3 · AUDIT FINAL MP4 BERSUBTITEL (Sebelum Kirim / Upload)
- [ ] **Post-Encode MP4 True-Peak Gate (`≤ -1.5 dBTP`):** Wajib cek `ffmpeg -af ebur128=peak=true` **langsung pada file `.mp4` FINAL setelah encode AAC** (otomatis dijalankan oleh `Studio/Alat/mux_subtitles_ffmpeg.py` — mencegah lonjakan *inter-sample* AAC `+3,7 dBTP`!).
- [ ] **Inspeksi Visual 12-Panel dari MP4 Final:**
  - Subtitel 100% cocok kata-per-kata dengan audio final.
  - 0% teks terpotong tepi kiri/kanan `1080 px` (auto-fit `max_width = 900 px`).
  - Zona aman UI TikTok/Reels terjaga (`Y: 1340–1600 px`, margin kanan bebas ikon like/komen).
- [ ] **Seamless Infinite Loop & Kebersihan File:** Frame akhir menyambung mulus ke Frame 0, `-map_metadata -1` terpasang, dan seluruh file sementara (`_tmp_*_frames`, strip PNG subtitel) sudah terhapus bersih.
