# RULES · Keamanan Hardware Jangka Panjang (SSD, RAM/Swap, Thermal — Mac Apple Silicon)

**Berlaku untuk:** Seluruh skrip render, audio MLX, dan alur kerja agen di `Cerita-AI/` · **Status:** Aturan Wajib (hasil audit hardware Mac M5 24 GB / SSD 926 GiB).

## 1. Encoder Hardware Wajib (`h264_videotoolbox`) — Anti-Panas & Hemat RAM 5,4×
- **DILARANG** memakai software `libx264` multi-thread bebas (terbukti menyedot ~790 MiB RAM & 15 thread CPU).
- **WAJIB** memakai Media Engine perangkat keras Apple Silicon:
  ```bash
  -c:v h264_videotoolbox -profile:v high -q:v 72 -allow_sw 0 -pix_fmt yuv420p
  ```
  (Terbukti menurunkan puncak RAM grup render dari `882,7 MiB` → **`162,2 MiB`** pada `167 FPS` dengan beban daya/panas sangat rendah).
- Saat melakukan *batch render* > 2 menit atau beberapa episode berturut-turut, sisipkan **jeda pendinginan 3–5 detik** antar episode.

## 2. Nol Memory Leak, Nol Komputasi Berulang & Nol Tulis SSD Boros (STANDAR V5)
- **WAJIB Arsitektur Multi-Shot Terisolasi (`Studio/Alat/render_multishot.py`):** Dilarang membuat skrip render monolitik 1.500+ frame dalam 1 proses Blender. Pecah episode (40–60 dtk) menjadi 6–10 shot (`Sh01..Sh08`, @ 5–10 dtk). Setiap shot jalan di proses `blender -b` terpisah lalu langsung exit (0% *memory leak* lintas shot!), langsung di-encode via `h264_videotoolbox` dan frame sementara langsung dihapus (puncak SSD `< 50 MB`, bukan `3,1 GB`!), serta memakai **cache SHA-256 per shot** (revisi 1 adegan = render ulang 2 menit saja!).
- **WAJIB Subtitel 1-Pass Overlay (`Studio/Alat/mux_subtitles_ffmpeg.py`) — PENSIUNKAN SWIFT SUBTITLES:** Dilarang menggambar ulang 1.500+ PNG penuh lewat Swift/CoreText. Gunakan `mux_subtitles_ffmpeg.py` (Python Pillow membuat ~18–60 strip PNG transparan kecil < 3 MB dalam < 1 detik → ditempel dalam 1 pass `ffmpeg` + `h264_videotoolbox` + `aac_at 320k` + otomatis audit True Peak MP4 `≤ -1,5 dBTP` + langsung hapus strip sementara).
- **Master Rig Linking & Mixamo NLA (`Studio/Master-Rigs/` & `Studio/Alat/mixamo_nla_helper.py`):** Karakter utama ditautkan via `Library Linking` (0% *rebuild* per episode, 100% konsisten), dan tiap shot hanya memuat objek yang tampil di kamera.
- **Cache Bertingkat SHA-256:**
  - Setiap shot visual di-cache di `_shots_cache/cache_index.json`.
  - Klip dialog `VoxCPM2` di-cache **per kalimat** (`clips/cache.json`) agar revisi 1 kalimat tidak mengulang seluruh episode.

## 3. Penjagaan RAM, Swap & Ruang Kosong SSD
- **Serialisasi Heavy Compute (Maks 1 Tugas Berat Lokal):** Dilarang menjalankan `VoxCPM2` (MLX) dan render 3D/ffmpeg bersamaan di mesin lokal. Subagen paralel hanya boleh untuk **riset, penulisan skrip `.md`, atau desain aset ringan**.
- **Wajib Lewat `render_guard.py`:**
  - Render 3D + VideoToolbox: `--rss-mib 2048 --timeout 300`
  - Sintesis audio `VoxCPM2-4bit`: `--rss-mib 6144 --timeout 240` (bebaskan cache lewat `gc.collect()` + `mx.clear_cache()` antar klip).
- **Pre-Flight Check Swap & Ruang Kosong SSD:**
  - Target sehat ruang kosong SSD: **minimal 15–20%** kapasitas disk (~140–185 GiB pada SSD 926 GiB). Jika turun di bawah **10% (< 90 GiB)**, wajib bersihkan cache (`uv cache clean`, model HF tidak terpakai) sebelum batch produksi besar; *hard stop* bila < 30 GiB.
  - Periksa `vm.swapusage` sebelum sesi render panjang — bila swap terpakai > 6 GiB, sarankan tutup aplikasi/browser berat terlebih dahulu.
- **Auto-Cleanup & Nol Data Leak:** Hapus otomatis file stem sementara (`*_premaster.wav`, `*_dialogue.wav`, `KF_*.png` setelah contact sheet lulus) dan wajib pasang `-map_metadata -1` pada semua output audio/video final.

## 4. Konfigurasi Utama `.env` (Mac EEVEE Raytracing Default + RunPod Opsional)
- Sumber kebenaran setting studio ada di **`.env`** (`Cerita-AI/.env`):
  - Default aktif: **`RENDER_BACKEND=local_mac`**, **`RENDER_ENGINE=BLENDER_EEVEE`**, **`EEVEE_USE_RAYTRACING=1`**, **`EEVEE_USE_FAST_GI=1`**, **`EEVEE_SAMPLES=12`**, **`EEVEE_FRAME_FORMAT=JPEG` (`q=96`)**, **`RUNPOD_ENABLED=0`**.
  - Pustaka aset foto-realistis CC0 terpasang lokal di **`Studio/Assets-Photoreal/`** dan langsung di-load lewat **`Studio/Alat/photoreal_eevee_mac.py`** (membaca `.env` secara otomatis — nol butuh NVIDIA!).
- **Aturan Anti-Tabrakan Proses Berat:** Jangan menjalankan dua proses render Blender atau *test render* bersamaan di Mac (tunggu satu selesai sebelum mulai yang berikutnya agar GPU Metal & swap tetap aman).
- **Profil Percepatan Render Lokal Mac (2–3× Lebih Cepat tanpa Membuang 12 Pilar):**
  - Gunakan format sementara **JPEG quality `96`** (atau PNG compression `0`) alih-alih PNG kompresi tinggi untuk memangkas waktu tulis CPU ~5 menit & tulis SSD `3,1 GB → ~350 MB`.
  - Nonaktifkan `Planar Reflection Probe` pada seluruh shot langit / *close-up* yang tidak menampilkan permukaan lantai basah (mempercepat 4–5× pada shot berat).
  - Untuk produksi cepat (10–15 menit/episode): `taa_render_samples = 8–12`, `shadow_ray_count = 1`, durasi padat `40–50 detik`, atau render `864×1536` lalu upscale Lanczos ke `1080×1920`.
- **Opsi RunPod GPU (Hanya Jika Diaktifkan User):** Jika suatu saat `RUNPOD_ENABLED=1` di `.env` dan `python3 Studio/RunPod/runpod_dispatch.py status` menghasilkan exit `0`, offload render berat lewat `runpod_dispatch.py run ... --auto-stop` (lihat [`Studio/RunPod/RUNPOD-SOP.md`](Studio/RunPod/RUNPOD-SOP.md)).
