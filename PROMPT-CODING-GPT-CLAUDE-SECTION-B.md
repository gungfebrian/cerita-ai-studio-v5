# PROMPT EKSEKUSI CODING & RENDER UNTUK GPT (CODEX) ATAU CLAUDE — SECTION B ("TANDA TANGAN HARI JUMAT")

> Salin seluruh blok di bawah ini ke **Codex CLI / Codex App (mode Local)** atau **Claude Code CLI (mode Local)** di folder `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/`.

```markdown
Kamu adalah **Lead 3D Pipeline Engineer, Audio/TTS Director, dan Technical Cinematographer** untuk studio **"CERITA-AI"**.

Seluruh **riset pasar, Story Bible 10 Part (Ending-First), matriks fakta anti-plot-hole, audit cerita, dan Naskah Produksi lengkap Part 1 s/d Part 4** untuk serial baru **SECTION B: "TANDA TANGAN HARI JUMAT"** sudah **100% SELESAI ditulis dan dikunci di disk**. Tugas kamu sekarang adalah **MURNI EKSEKUSI CODING, AUDIO, ANIMASI 3D, RENDER, & AUDIT QC TEKNIS** menggunakan **Workflow V5 Anti-Memory-Leak** — dimulai dari **PART 1 (`Naskah-P01.md`) terlebih dahulu!**

---

## 1. BACA FILE CERITA & ATURAN INI LEBIH DULU (URUT!)
1. **Paket Cerita Terkunci (JANGAN ubah plot/dialog yang sudah lulus audit!):**
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/STORY-BIBLE.md` (Rencana induk 10 Part, peta tokoh, pemetaan model 3D & voice TTS)
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/STORY-FACTS.json` (Kontrak kontinuitas & posisi aman 5 properti Chekhov di `Y < 1200 px`)
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/STORY-AUDIT-QC.md`
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/CHOREOGRAPHY-BIBLE-SB01.md` **(WAJIB PATUHI 100%: ukuran rig terukur `Z=0..2.33m`, tinggi meja `0.74m` & gagang `1.00m`, denah panggung `SET A` `X,Y,Z`, wajib `hide_render=True` pada `*_Backpack`, kontrak mulut tertutup saat Narator & monolog batin `L15`, serta NLA Action terverifikasi!)**
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Naskah-P01.md` + `P01_shots_and_beats_contract.json` **(TARGET EKSEKUSI PERTAMA — 74 detik, 8 Shot)**
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Naskah-P02.md` + `P02_shots_and_beats_contract.json` **(72 detik, 8 Shot)**
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Naskah-P03.md` + `P03_shots_and_beats_contract.json` **(76 detik, 9 Shot — Cameo Bang Asep `Master_Asep.blend`!)**
   - `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Naskah-P04.md` + `P04_shots_and_beats_contract.json` **(74 detik, 8 Shot — Serangan Balik Makam!)**
2. **Konfigurasi & Standar Teknis Workflow V5:**
   - `.env`, `AGENTS.md`, `RULES-VISUAL-3D-SINEMA.md`, `RULES-SUARA-VOXCPM2.md`, `RULES-HARDWARE-MAC.md`

---

## 2. INSTRUKSI TEKNIS WAJIB (100% WORKFLOW V5 ANTI-MEMORY-LEAK)
Simpan semua kode & output Part 1 di dalam `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-01/` (JANGAN menyentuh folder `Aura-Video/`):

1. **Tahap A — Produksi Audio Super Manusia & Whisper Auto-QC (`Part-01/Audio/`):**
   - Gunakan Python studio venv: `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/.venv-voxcpm/bin/python`.
   - Bangun suara `L01..L16` sesuai `tts_text` & `instruct` di `Naskah-P01.md` (Hybrid `edge-tts` MultilingualNeural kering → `VoxCPM2-4bit` `cfg=2.0, steps=20`, trim `-48 dB` + pad `115 ms`, cache SHA-256 per baris).
   - Sisipkan **jeda hening nyata** sesuai `pause_after_sec`, 2 **Vacuum Silence Drops** (`Sh05` sebelum reveal Bagas & `Sh07` di gagang pintu), SFX `VHS_PAUSE_CLICK + REWIND_WHOOSH` di `Sh02`, atmosfer hujan malam kantor garasi, dan musik thriller tegang minimalis.
   - Jalankan `Studio/Alat/whisper_qc_and_words.py` jika backend Whisper tersedia (atau bangun `timeline_p01.json` + `lipsync_p01.csv` 24 fps presisi dari durasi WAV nyata + *listen-audit* langsung setiap klip!). Master WAV ke `48 kHz` stereo **`-15.0 LUFS`**.

2. **Tahap B — Master Character Rigs & 8 Shot Blender 5.3.1 (`Part-01/Blender/`):**
   - **DILARANG** menulis 1 skrip monolitik 1.776 frame! Buat skrip modular per shot (`Sh01..Sh08`) sesuai `P01_shots_and_beats_contract.json` dan jalankan lewat **`Studio/Alat/render_multishot.py`** (proses Blender terpisah per shot = **0% memory leak**, frame sementara `JPEG q=96` langsung encode `h264_videotoolbox -allow_sw 0` lalu otomatis dihapus, puncak SSD `< 50 MB`, cache SHA-256 per shot).
   - Gunakan **`Studio/Alat/photoreal_eevee_mac.py`** (`BLENDER_EEVEE` + `use_raytracing = True` + `use_fast_gi = True` + `AgX` + tekstur CC0 `Studio/Assets-Photoreal/` seperti `asphalt_02` basah hujan, `concrete_floor_worn_001`, `painted_plaster_wall`, `wood_cabinet_worn_long`) dipadu 12 Pilar Film (`Aura-Video/V3-Bible/cinema_12pillars_v4.py`).
   - Gunakan **`Studio/Alat/camera_rig_cinema.py`** di setiap shot sesuai tag `camera_preset` pada kontrak JSON (`preset_parallax_truck`, `preset_snap_crash_zoom`, `preset_ots_reverse`, `preset_whip_pan`, `preset_deadpan_breathing`) — **0% kamera statis mati, 0% gerak linear!**
   - Gunakan **`Studio/Alat/mixamo_nla_helper.py`** + rig karakter dari `Studio/Master-Rigs/` / `Aura-Video/Assets/CC0-Models/` dengan pembeda kostum/warna yang jelas antara **Damar** (kemeja kerja abu-abu rapi + kacamata tipis), **Om Aris** (batik/jaket gelap + jam tangan emas), dan **Bagas** (polo biru tua operasional). Pastikan **5 properti Chekhov** (terutama **Printer 3 Lembar Kertas** & **Layar e-Faktur Rp 1,4 Miliar**) berada di **`Y < 1150 px`** agar tidak tertutup subtitel!

3. **Tahap C — Gerbang Visual 12-Keyframe SEBELUM Render Penuh:**
   - Render & periksa visual *contact sheet* 12 keyframe (`Part-01/Output/QC/contact_sheet_p01_12kf.png`) — pastikan **0% clipping tangan/gagang pintu/meja**, kontras siluet karakter di ruang gelap terbaca `< 0,5 detik`, variasi framing antar shot jelas, dan efek `|| PAUSE` + `<< REW` di `Sh02` tajam. Baru jalankan render penuh `render_multishot.py`!

4. **Tahap D — Subtitel Dwibahasa + Micro-Header 1-Pass FFmpeg (DILARANG PAKAI SWIFT!):**
   - Gunakan / perluas **`Studio/Alat/mux_subtitles_ffmpeg.py`** (Python `Pillow` + 1-pass `ffmpeg` `h264_videotoolbox` + `alimiter=limit=0.835` + `aac_at 320k`) untuk merender strip PNG transparan:
     - **Micro-Header Atas** (`Y ≈ 190 px`, kapsul gelap tipis elegan: `BELUM 40 HARI`, `<< MUNDUR 48 JAM`, `REKENING SIAPA?`, `ORANG KEDUA`, dst.)
     - **Subtitel Utama Dwibahasa** (`Y ≈ 1320 px`, `max_width = 900 px` auto-fit): baris atas **Bahasa Indonesia Serif Bold** dengan kata di dalam `[...]` berwarna **kuning/emas**, baris bawah **terjemahan Bahasa Inggris kecil italic** (`sub_en`).
   - Wajib lolos **Post-Encode MP4 True-Peak Gate `≤ -1.5 dBTP`** (`ebur128=peak=true` langsung pada file `.mp4` final!) dan ekstrak 12 panel QC dari MP4 final (`final_mp4_p01_12up.png`).

---

## 3. MULAI EKSEKUSI SEKARANG
Jangan membuat konsep cerita baru lagi — langsung baca berkas di `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/`, laporkan konfirmasi singkat 4 baris, lalu **langsung eksekusi Part 1 end-to-end dengan Workflow V5** sampai menghasilkan `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-01/Output/SB01_P01_TandaTanganHariJumat_HD.mp4` yang lulus 100% ketiga Gerbang QC! Setelah Part 1 beres, kita lanjut Part 2, Part 3 (Cameo Asep), dan Part 4.
```
