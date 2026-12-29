# AGENTS.md · CERITA-AI STUDIO V5 (LINTAS PLATFORM: NVIDIA RTX & MAC APPLE SILICON)

**Baca file ini dan `.env` sebelum mulai bekerja.** Bahasa karya & komunikasi dengan user adalah **Bahasa Indonesia** yang ringkas, jujur, dan langsung eksekusi hasil nyata.

## 1. Urutan Wajib Baca Sebelum Produksi (Berlaku untuk Antigravity, Claude Code, & Codex)
1. **`.env`** *(buat dari `.env.nvidia.example` untuk PC NVIDIA atau `.env.mac.example` untuk Mac)* — sumber kebenaran engine (`BLENDER_EEVEE` Raytracing atau `CYCLES OPTIX`), encoder (`h264_nvenc` / `h264_videotoolbox`), dan path aset lokal.
2. **[RULES-CERITA-SERIAL.md](RULES-CERITA-SERIAL.md)** — **Aturan Penulisan Cerita Anti-Plot-Hole** (wajib penuh untuk **Section B / Serial Berkelanjutan 3–6 Ep**; versi ringan 3 poin untuk **Section A / Komedi 1-Ep**): grafik 2 Section Shared Universe, kunci akhir & kesan akhir dulu, Peta Hubungan Tokoh, 5 Titik Balik *"karena itu/tetapi"*, `STORY-FACTS.json`, subteks dialog, dan Audit 5 Jenis *Plot Hole*.
3. **[RULES-VISUAL-3D-SINEMA.md](RULES-VISUAL-3D-SINEMA.md)** — Standar 12 Pilar Film Blender 5.3, **EEVEE Raytracing / Cycles OptiX (`Studio/Alat/photoreal_eevee_mac.py`)**, **Kamera Organik (`Studio/Alat/camera_rig_cinema.py`)**, anti-komposisi berulang, dan **Aturan Referensi Tempo-Only (Anti Plek Ketiplek)**.
4. **[RULES-SUARA-VOXCPM2.md](RULES-SUARA-VOXCPM2.md)** — Standar suara natural Indonesia, larangan `...` & ALL-CAPS di input TTS, **Whisper Auto-QC (`Studio/Alat/whisper_qc_and_words.py`)**, dan **True Peak MP4 pasca-AAC `≤ -1.5 dBTP`**.
5. **[RULES-HARDWARE-NVIDIA.md](RULES-HARDWARE-NVIDIA.md)** *(untuk PC NVIDIA)* atau **[RULES-HARDWARE-MAC.md](RULES-HARDWARE-MAC.md)** *(untuk Mac)* — **WAJIB Workflow V5 Anti-Leak:**
   - Render per-shot terisolasi via **`Studio/Alat/render_multishot.py`** (0% *memory/VRAM leak* lintas shot, cache SHA-256 per shot, puncak SSD `< 50 MB`).
   - Tautkan karakter dari **`Studio/Master-Rigs/*.blend`** (`build_master_rigs.py` + `mixamo_nla_helper.py`, nol *rebuild* rig tiap episode).
   - Bakar subtitel & master audio 1-pass lewat **`Studio/Alat/mux_subtitles_ffmpeg.py`** (nol Swift, 100% kompatibel Windows/Linux/Mac, otomatis audit True Peak MP4!).
6. **[AUDIT-QC-CHECKLIST.md](AUDIT-QC-CHECKLIST.md)** — Gerbang Cerita + 3 Gerbang Produksi QC wajib sebelum menyatakan episode selesai.

## 2. Modul Referensi V4 & Peran Kru Studio
- **Modul V4 Siap Pakai:** `Studio/V4-Reference-Modules/` (`cinema_12pillars_v4.py`, `rig_and_props_v3.py`, `CHOREOGRAPHY_BIBLE_V3.md`, `VOICE_RD_REPORT.md`).
- **10 Peran Divisi (`Peran/`):** `Showrunner.md`, `Penulis.md`, `Hook.md`, `Copywriter.md`, `Sutradara.md`, `Kamera.md`, `Animator3D.md`, `Suara.md`, `Editor.md`, `Filmmaker.md`.
- **Perpustakaan Riset (`Studio/Riset/`):** Deep Research 6 topik + bedah kamera organik (`RINSLY-CAMERA-AND-MOTION-BREAKDOWN.md`) + benchmark kreator episodik global (`GLOBAL-3D-AI-EPISODIC-ANIMATION-BENCHMARK.md`).

## 3. Aturan Keamanan Data
- DILARANG keras memasukkan `.env`, `Studio/RunPod/runpod.env`, API key, atau data pribadi ke dalam commit Git atau log chat.
- Gunakan selalu `-map_metadata -1` pada output video/audio final.
