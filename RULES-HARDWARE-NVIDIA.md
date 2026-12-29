# RULES · Keamanan & Optimasi Hardware NVIDIA RTX (Windows / Linux — Workflow V5)

**Berlaku untuk:** Seluruh produksi di PC Windows/Linux dengan GPU NVIDIA RTX (`RENDER_BACKEND=nvidia_pc` di `.env`).

## 1. Pilihan Engine Render Optimal di NVIDIA RTX
- **Mode Cepat & Produksi Harian (`RENDER_ENGINE=BLENDER_EEVEE`):**
  - Blender 5.3 `BLENDER_EEVEE` + `use_raytracing = True` + `use_fast_gi = True` + `samples = 12`.
  - Waktu render di RTX 3060–4090: hanya **~3–8 menit** untuk episode 50 detik (`1.200 frame`), kualitas refleksi & GI mendekati film!
- **Mode Film Sinema Raytracing (`RENDER_ENGINE=CYCLES` + `CYCLES_DEVICE=OPTIX`):**
  - Wajib aktifkan **HANYA GPU OptiX** (`d.use = (d.type != "CPU")` — matikan CPU agar tidak menahan pipeline GPU!).
  - Wajib aktifkan **OptiX Denoiser / OpenImageDenoise**, `use_adaptive_sampling = True` (`0.03`), `samples = 32–64`, dan `transparent_max_bounces = 8` (mencegah ledakan waktu render di adegan dedaunan).
  - Otomatis dikonfigurasi oleh `Studio/Alat/photoreal_eevee_mac.py` (`configure_render_engine(scene)`).

## 2. Encoder Hardware Wajib (`h264_nvenc`) & Zero SSD Bloat
- Gunakan **`h264_nvenc -preset p5 -rc vbr -cq 18 -b:v 0 -profile:v high -pix_fmt yuv420p`** (aktif otomatis di `render_multishot.py` & `mux_subtitles_ffmpeg.py`).
- **WAJIB Multi-Shot Terisolasi (`Studio/Alat/render_multishot.py`):**
  - Setiap shot (`Sh01..Sh08`) jalan di proses Blender terpisah lalu langsung exit → **0% VRAM/RAM leak lintas shot**.
  - Output frame sementara `JPEG q=96` langsung di-encode jadi MP4 shot lalu dihapus otomatis → **puncak SSD < 50 MB** (bukan 3 GB PNG!).
  - Cache SHA-256 per shot → revisi 1 adegan di RTX selesai **< 60 detik**!

## 3. Pipeline Audio & Whisper CUDA (Serialisasi VRAM)
- Jangan menjalankan **Blender Cycles/EEVEE** dan **VoxCPM2 / faster-whisper CUDA** secara bersamaan pada GPU VRAM ≤ 12 GB (mencegah `CUDA Out of Memory`). Jalankan berurutan: Audio + Whisper QC dulu (`torch.cuda.empty_cache()`), baru render Multi-Shot Blender.
- **Pembakaran Subtitel 1-Pass (`Studio/Alat/mux_subtitles_ffmpeg.py`):** Tidak membutuhkan Swift/macOS — memakai Pillow + `Georgia Bold` (Windows) / `Liberation Serif Bold` (Linux) + `h264_nvenc` + `alimiter` + `aac 320k` + otomatis audit True Peak MP4 `≤ -1.5 dBTP`.
