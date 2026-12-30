# Film 03 · *Talangin Dulu Ya* — Episode 01 ("Temen Gue Ngaku Bokek")

## 1. Dua Versi Video Final (9:16 · 720×1280 · 30 fps · `h264_videotoolbox` · AAC 48 kHz · -15.0 LUFS)
- **Versi RAW (Akting Kasar Polos `bangsat` / `anjing`):**  
  [F03-E01-Talangin-Dulu-Ya-RAW.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/03-Talangin-Dulu-Ya/E01/Output/F03-E01-Talangin-Dulu-Ya-RAW.mp4) (`49.2 dtk` · `8.80 MiB`)
- **Versi BLEEP-FYP (Sensor Bleep Komedi `1 kHz` + Subtitel `b*ngsat` / `anj*ng` Aman Algoritma):**  
  [F03-E01-Talangin-Dulu-Ya-BLEEP-FYP.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/03-Talangin-Dulu-Ya/E01/Output/F03-E01-Talangin-Dulu-Ya-BLEEP-FYP.mp4) (`49.2 dtk` · `8.80 MiB`)
- **Video Film Sebelumnya (Empat Menit V4 — bila ingin dikirim bareng):**  
  [E01-Empat-Menit-Demo30s-V3.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/E01-Demo30s-V3/Output/E01-Empat-Menit-Demo30s-V3.mp4) (`39.9 dtk` · `11.72 MiB`)

### Contact Sheet 10 Keyframe Verifikasi (Set Kafe Jakarta · Dika & Rafi)
![10-Frame QC Contact Sheet — Film 03 E01](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/contact_sheet_f03_e01.png)

## 2. Verifikasi Kualitas & Efisiensi Hardware
- **2 Suara Baru (`VoxCPM2-4bit` 48 kHz, nol daur ulang Sari/Bima):** Jangkar baru `dika_Anchor.wav` (cowok Jakarta lelah ↔ meledak sarkas) & `rafi_Anchor.wav` (cowok Jaksel *self-reward* santai). Nol `...` di input TTS — semua jeda bersih, ritme komedi *internal monologue ↔ fake-polite convo* sudah didengar langsung di kedua master audio (`RAW` & `BLEEP`).
- **Visual 3D & Shader:** Set kafe Jakarta baru dengan IBL daylight netral `5400K` + **Hardware Metal SSAO** (nol warna kuning pekat), otomatis berganti ke rim merah *DALAM HATI* saat monolog batin (mulut Dika membeku sopan saat VO batinnya meledak!).
- **Hardware Telemetry (`render_guard.py`):**
  - Audio (`VoxCPM2-4bit` 2 anchor + 14 baris + 2 master `-15.0 LUFS`): peak **1,745.7 MiB** (54.9 dtk).
  - Render 3D `EngineF03` + **`h264_videotoolbox`**: **277 FPS** (5.4 dtk/video), puncak RAM total grup hanya **`133.4 MiB`** (0 dump PNG, 0 orphan).
