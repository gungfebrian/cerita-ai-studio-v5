# Demo Produksi V4 (Perbaikan Voice Over, Hook Monolog Batin, Shader IBL+SSAO & VideoToolbox)

- **Video Final Terbaru (`39.9 dtk` · 9:16 · 720×1280 · 30 fps · `h264_videotoolbox` + AAC 48 kHz · -15.0 LUFS):**  
  [E01-Empat-Menit-Demo30s-V3.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/E01-Demo30s-V3/Output/E01-Empat-Menit-Demo30s-V3.mp4)
- **Master Audio V4:** [E01_v3_master.wav](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/E01-Demo30s-V3/Audio/E01_v3_master.wav)

### Contact Sheet 10 Keyframe V4 (Neutral Daylight IBL + Metal SSAO — Nol Kuning!)
![10-Frame QC Contact Sheet V4](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/contact_sheet_v4_final.png)

## Ringkasan 4 Perbaikan Besar yang Sudah Diterapkan

1. **Voice Over Natural (Bug `...` Dilamain & Nada Nanya `"Putus ya?"` Dihapus Total)** — [produce_audio_v4.py](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/E01-Demo30s-V3/Audio/produce_audio_v4.py):
   - Semua tanda `...` dihilangkan dari teks input `VoxCPM2`; jeda dramatis kini memakai **hening nyata di Python** antar kalimat bertanda baca tegas (`.` / `?` / `!`).
   - `"Permisi, Mbak Sari?"` & `"Mau pinjem pulpen? Ini."` kini terdengar jernih, singkat, dan wajar.
   - *Voice memo* dipisah jadi dua take terpisah dengan jeda `0,42 dtk` nyata: **`"Ri, ini aku yang tadi pagi."`** → **`"Maaf. Kita putus."`** (intonasi turun berat & tegas, bukan nada bertanya).
2. **Pembukaan Monolog Batin yang Relate & Emosional:**
   - Dibuka langsung lewat narasi batin Sari (tanpa bibir ikut komat-kamit di layar): *"Di duniaku, kalau mau beli air, bayarnya pakai ingatan. Dan tiap minggu, pacarku selalu milih lupa sama aku. Aku selalu penasaran, berapa lama sampai dia jatuh cinta lagi."* → disambung Bima: *"Paling lama empat menit. Rekor tuh!"*.
3. **Shader & Lighting Baru (Nol Kuning Pekat + IBL Netral + Metal SSAO):**
   - Menambahkan **peta lingkungan IBL pesisir netral (`5600K`)** + fill biru langit lembut untuk menyeimbangkan warna kulit (tidak lagi kuning-sepia) serta **Hardware Metal SSAO** (`screenSpaceAmbientOcclusionIntensity = 1.45`) + *baked chin/hairline AO* di [V3Core.swift](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/E01-Demo30s-V3/EngineV3/V3Core.swift), [V3WorldAndLighting.swift](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/E01-Demo30s-V3/EngineV3/V3WorldAndLighting.swift), dan [V3DirectorAndMain.swift](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/E01-Demo30s-V3/EngineV3/V3DirectorAndMain.swift).
4. **Upgrade Keamanan Hardware Langsung Aktif (Sesuai Audit):**
   - Encoder pindah ke **Apple M5 Hardware `h264_videotoolbox`** → puncak RAM seluruh grup render turun **5,4×** dari `882,7 MiB` menjadi hanya **`162,2 MiB`** (167 FPS, beban CPU sangat rendah & dingin).
   - Cache per-dialog SHA-256 (`clips_v4/cache_v4.json`), auto-cleanup stem WAV sementara, dan 8 cache tekstur waveform ponsel (nol `CGImage` churn).
