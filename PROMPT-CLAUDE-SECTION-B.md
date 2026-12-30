# PROMPT SIAP SALIN UNTUK CLAUDE — PRODUKSI SERIAL BARU SECTION B (DIMULAI DARI EPISODE 1 · WORKFLOW V5)

> Salin seluruh blok di bawah ini dan kirim langsung ke **Claude Code CLI** (di folder `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI`).

```markdown
Kita akan membuat **SECTION B — Serial Animasi 3D Berkelanjutan Baru** (berbeda dari Section A komedi Asep Ep 1–2 yang sudah selesai; **JANGAN ubah atau timpa file `Aura-Video/Output-V4` maupun `Aura-Video/Episode-02`**).

Riset pasar & bedah referensi sudah disiapkan lengkap di disk. **WAJIB baca file-file berikut terlebih dahulu sebelum merancang apa pun:**
1. `Studio/Riset/MARKET-RESEARCH-SERIAL-SECTION-B.md` (Peta Blue-Ocean Indonesia 2025–2026, psikologi retensi, format Narator-First, strategi Part 1–12 & Full Movie YouTube)
2. `Studio/Riset/TINTA-HITAM-16PART-ESSENCE-BREAKDOWN.md` (Esensi mesin viral 526K likes — **WAJIB Anti Plek Ketiplek: dilarang menyalin tema perselingkuhan suami-istri/auditor/Labuan Bajo!**)
3. `RULES-CERITA-SERIAL.md` (WAJIB PENUH: kunci Akhir & Kesan Akhir dulu, Peta Hubungan Tokoh, 5 Titik Balik *"karena itu/tetapi"*, `STORY-FACTS.json`, subteks dialog, & Audit 5 *Plot Hole*)
4. `.env`, `AGENTS.md`, `RULES-VISUAL-3D-SINEMA.md`, `RULES-SUARA-VOXCPM2.md`, dan `RULES-HARDWARE-MAC.md`

---

## ATURAN KREATIF & PRODUKSI WAJIB (WORKFLOW V5)
1. **Orisinal & Segar (Section B):**
   - Buat **serial cerita baru** berbasis salah satu peluang *Blue Ocean* dari `MARKET-RESEARCH-SERIAL-SECTION-B.md` (bukan perselingkuhan suami-istri standar, bukan pengulangan Asep Ep 1–2).
   - **Peran Asep (Shared Universe):** Tokoh utama adalah **karakter baru** (maksimal 3–4 tokoh inti untuk hemat rig 3D), sedangkan **Asep (`Studio/Master-Rigs/Master_Asep.blend`)** boleh masuk sebagai **cameo sampingan 3–5 detik** di salah satu episode (sebagai saksi / pemegang *Chekhov's Gun* untuk efek *cross-traffic* fans!).
   - Rancang kerangka cerita agar **kuat dipanjangkan sampai 8–12 Part** (antagonis pintar & menyerang balik di tengah cerita), dan kunci **peta detail Part 1, 2, 3, dan 4** secara rapat sebelum mulai produksi — lalu **eksekusi produksi dimulai dari Episode 1 (Part 1) terlebih dahulu!**
2. **Format Produksi Cepat & Viral:**
   - Gaya **Narator-First** (1 Narator Indonesia berwibawa + dialog kunci pendek yang penuh subteks — ramah TTS: 0% `...`, 0% ALL-CAPS), durasi **60–80 detik** untuk Part 1.
   - Pembukaan Part 1 wajib memakai teknik **Flash-Forward Paradoks (10–12 dtk) → `|| PAUSE` + `<< REW` VHS Glitch → "Tapi kita mundur dulu..."**, diakhiri **Cliffhanger + Pertanyaan Tajam di layar (`BERSAMBUNG`)** + caption debat komentar.
   - Subtitel mendukung **dwibahasa** (Indonesia besar + kata kunci sorotan kuning di atas; terjemahan Inggris kecil italic di bawah) + *micro-header* singkat di atas layar.
3. **WAJIB 100% WORKFLOW V5 ANTI-MEMORY-LEAK (JANGAN PAKAI CARA LAMA!):**
   - Simpan semua file serial baru di folder terpisah: `Serial-Section-B/<Nama-Serial>/`.
   - **DILARANG** membuat skrip render monolitik 1.500 frame dalam 1 proses Blender → WAJIB pecah per shot (`Sh01..Sh08`) dan jalankan lewat **`Studio/Alat/render_multishot.py`** (cache SHA-256 per shot, puncak SSD `< 50 MB`, 0% memory leak).
   - **DILARANG** membuat/compile program Swift untuk subtitel → WAJIB pakai **`Studio/Alat/mux_subtitles_ffmpeg.py`** (1-Pass Pillow + FFmpeg `h264_videotoolbox` + `alimiter` + `aac_at 320k` + otomatis audit **True Peak MP4 ≤ -1,5 dBTP**).
   - WAJIB pakai **`Studio/Alat/camera_rig_cinema.py`** (kamera organik 2-lapis *handheld breathing*, *snap-and-settle*, *parallax*, 0% beban GPU) + **`Studio/Alat/photoreal_eevee_mac.py`** (`BLENDER_EEVEE` Raytracing + Fast GI + aset `Studio/Assets-Photoreal/`).
   - WAJIB lolos **Gerbang Cerita (Audit 5 *Plot Hole*) + 3 Gerbang QC** (Audio/Whisper + 12-Keyframe Contact Sheet + 12-Panel Final MP4 & True Peak `≤ -1,5 dBTP`).

---

## LANGKAH PERTAMAMU SEKARANG (JANGAN LANGSUNG RENDER DULU!)
1. Setelah membaca semua file riset & rules di atas, **usulkan 3 konsep serial orisinal baru Section B** (masing-masing singkat & tajam: Judul, Klaster Blue-Ocean, Kesan Akhir & Ending Part 12, Premis 1 kalimat, Hook Flash-Forward 10 detik Part 1, Gambaran Alur Part 1–4, dan ide Cameo Asep).
2. Tunggu saya memilih **1 konsep** (dan menambahkan 1 detail nyata khas Indonesia agar tidak generik).
3. Setelah saya pilih, baru kamu susun **`STORY-BIBLE.md` + `STORY-FACTS.json` (kunci Part 1–4 & Ending + Audit 5 *Plot Hole*)**, lalu langsung eksekusi produksi penuh **Episode 1 (Part 1)** dengan Workflow V5 sampai MP4 final lulus semua QC!
```
