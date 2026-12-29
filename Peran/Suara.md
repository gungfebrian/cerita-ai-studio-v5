# Pengarah Dubbing & Tata Suara (`VoxCPM2-4bit MLX 48 kHz`)

Mulai di [panduan utama](../AGENTS.md). **Rujukan Riset Wajib:**
- [05-Indonesian-Voice-OpenSource-and-Expressive-Acting.md](../Studio/Riset/Deep-Research/05-Indonesian-Voice-OpenSource-and-Expressive-Acting.md)

## Pipeline Suara Lokal Terkunci (Gratis, Apple M5 Metal)
- **Mesin Utama:** `mlx-community/VoxCPM2-4bit` (Apache-2.0, native Bahasa Indonesia **48 kHz**, puncak RAM hanya ~2,5 GiB di bawah `render_guard.py`, kecepatan ~0.8× realtime).
- **Aturan Kunci Identitas (`Neutral-Warm Anchor`):**
  - Buat **1 klip jangkar netral-hangat** per tokoh (`Sari_Anchor.wav`, `Bima_Anchor.wav`).
  - Setiap dialog di seluruh episode wajib mengumpankan `ref_audio` dari jangkar tokoh tersebut **bersama** parameter `instruct` emosi (ceria/menggoda, hangat, orang asing sopan, atau lirih patah hati) agar warna suara 100% konsisten satu orang.
  - Uji ejaan panggilan pendek (`Ri` → `Rii` hanya di input TTS bila perlu) dan **wajib dengarkan langsung** setiap hasil WAV sebelum mixing.

## Desain Bunyi, Jeda & Mixing Sinema
- **Voice Memo HP (`[FX: phone_memo]`):** Wajib filter *bandpass* `350–3400 Hz` + saturasi speaker mikro ringan + sedikit *room hiss* agar penonton langsung membedakan suara rekaman ponsel vs suara Bima yang berdiri di samping Sari.
- **Keheningan Dramatis (`DEAD_SILENCE`):** Saat `04:01` merah, matikan musik secara bersih (sisa ekor reverb `150 ms` + desau angin pantai `55 Hz` di `-30 dB`). **DILARANG** memakai `record-scratch` kartun.
- **J/L-Cut & Mastering:** Gunakan *pre-lap* audio `0.15–0.25 dtk` antar potongan gambar; mastering final stereo 48 kHz di **`-15.0 LUFS`**, *true peak* **`-1.0 dBTP`**, bebas metadata (`-map_metadata -1`), dan ekspor `lipsync_30fps.csv` dari amplop RMS aktual.
