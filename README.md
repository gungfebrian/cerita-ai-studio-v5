# CERITA-AI · Studio Animasi 3D Vertikal 9:16 (Workflow V5 + Modul V4)

Repo ini berisi **seluruh arsitektur, aturan produksi, modul Blender 5.3, sistem kamera organik, sistem suara + Whisper Auto-QC, *checklist* audit QC, 10 persona kru studio, dan riset mendalam** untuk memproduksi animasi 3D vertikal 9:16 (TikTok / Reels / YouTube Shorts) menggunakan AI Agent (**Antigravity, Claude Code CLI, atau Codex CLI**).

Dirancang **lintas platform** — **siap penuh untuk PC Windows / Linux + GPU NVIDIA RTX** maupun **Mac Apple Silicon**.

---

## 1. Perbedaan Utama: PC NVIDIA (Kamu) vs Mac

| Komponen | Di PC NVIDIA (Windows / Linux) | Di Mac Apple Silicon |
| :--- | :--- | :--- |
| **File Konfigurasi** | Salin `.env.nvidia.example` → `.env` | Salin `.env.mac.example` → `.env` |
| **Render Engine** | **`BLENDER_EEVEE`** *(Raytracing + Fast GI, super cepat ~4–8 mnt/video!)* **ATAU** ubah 1 baris jadi **`CYCLES` + `OPTIX`** *(raytracing film Pixar di RTX!)* | `BLENDER_EEVEE` Raytracing + Metal |
| **Hardware Video Encoder** | **`h264_nvenc`** (`-preset p5 -cq 18`) | `h264_videotoolbox` (`-allow_sw 0`) |
| **Audio Encoder & Gate** | `alimiter` + `aac 320k` → wajib lulus **True Peak MP4 ≤ `-1.5 dBTP`** | `alimiter` + `aac_at 320k` → wajib lulus `≤ -1.5 dBTP` |
| **Whisper Auto-QC** | **`faster-whisper` (CUDA GPU)** — sangat cepat! | `mlx-whisper` (Apple Metal) |
| **Suara TTS Super Manusia** | `edge-tts` + **`VoxCPM2` (PyTorch CUDA)** | `edge-tts` + `VoxCPM2-4bit` (MLX) |
| **Subtitel Editorial Serif** | **`Studio/Alat/mux_subtitles_ffmpeg.py`** *(1-Pass Pillow + FFmpeg, auto-pakai `Georgia Bold` Windows / `Liberation Serif` Linux — nol Swift!)* | Sama persis (`mux_subtitles_ffmpeg.py`) |

---

## 2. Daftar Lengkap Apa Saja yang Harus Di-download (PC NVIDIA)

### A. Software Wajib (100% Gratis)
1. **Driver NVIDIA Studio / Game Ready terbaru** *(wajib untuk CUDA 12.x, OptiX, & NVENC)* → [nvidia.com/drivers](https://www.nvidia.com/Download/index.aspx)
2. **Blender 5.3.1 (atau 5.3.x terbaru)** → [blender.org/download](https://www.blender.org/download/)
3. **FFmpeg (Full build dengan dukungan `h264_nvenc`)**
   - Windows: `winget install Gyan.FFmpeg` *(atau unduh dari [gyan.dev/ffmpeg/builds](https://www.gyan.dev/ffmpeg/builds/))*
   - Ubuntu/Linux: `sudo apt install ffmpeg`
4. **Python 3.11 atau 3.12** → [python.org/downloads](https://www.python.org/downloads/) *(centang "Add Python to PATH" saat install di Windows)*
5. **Git** → [git-scm.com/downloads](https://git-scm.com/downloads)
6. **AI Coding Agent pilihanmu (CLI / Desktop Lokal):** **Google Antigravity**, **Claude Code CLI**, atau **Codex CLI** *(pastikan mode **Local** agar agent memakai GPU NVIDIA lokalmu, bukan sandbox CPU)*.

### B. Aset 3D & Tekstur Gratis (CC0 / Public Domain)
1. **Aset Fotorealistis Poly Haven (~240 MB — OTOMATIS 1 PERINTAH!):**
   - Tidak perlu unduh manual satu per satu! Cukup jalankan `python scripts/download_assets.py` → otomatis mengunduh **7 HDRI 2K**, **7 Paket PBR 2K** (aspal, beton aus, tanah hutan, lumpur daun, dinding plester, karat, kayu), dan **5 Model 3D Alam** (rumput, pakis, batu berlumut, pohon, tanaman pot) ke `Studio/Assets-Photoreal/`.
2. **Model Karakter & Kota Stylized CC0 (Opsional, Gratis):**
   - **KayKit Character Animations & Prototype Bits / City Builder (CC0)** → [kaylousberg.itch.io](https://kaylousberg.itch.io/) *(simpan `.glb` ke folder `Assets-CC0-Models/`)*.
   - **Quaternius Ultimate Modular / Sci-Fi / Monsters (CC0)** → [quaternius.com](https://quaternius.com/) *(simpan `.glb` ke `Assets-CC0-Models/`)*.
3. **15 Gerak Karakter Manusia Alami (Gratis di Mixamo):**
   - Ikuti daftar persis 15 file `.fbx` (*Without Skin*, *In Place*, 24/30 fps, total cuma ~2–3 MB) di [`Studio/Assets-Animations/MIXAMO-DOWNLOAD-LIST.md`](Studio/Assets-Animations/MIXAMO-DOWNLOAD-LIST.md) lalu taruh di `Studio/Assets-Animations/`.

---

## 3. Cara Setup Cepat di PC NVIDIA (~10 Menit)

```bash
# 1. Clone repo ini
git clone https://github.com/gungfebrian/cerita-ai-studio-v5.git
cd cerita-ai-studio-v5

# 2. Aktifkan konfigurasi NVIDIA (.env)
# Windows (CMD):  copy .env.nvidia.example .env
# PowerShell/Linux:
cp .env.nvidia.example .env

# 3. Buat Python virtual environment & install paket CUDA
python -m venv .venv
# Windows PowerShell:  .\.venv\Scripts\Activate.ps1
# Linux:               source .venv/bin/activate

pip install --upgrade pip
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements-nvidia.txt

# 4. Download otomatis 19 aset fotorealistis CC0 Poly Haven (~240 MB)
python scripts/download_assets.py

# 5. Cek semua hardware, NVIDIA NVENC, Blender 5.3, & library siap 100%
python scripts/check_nvidia_env.py
```

*(Opsional untuk suara super manusia lokal di CUDA GPU: install `voxcpm` sesuai dokumentasi resmi VoxCPM2 / HuggingFace — jika belum dipasang, `edge-tts` tetap jalan instan sebagai baseline).*

---

## 4. Isi Lengkap Workflow V5 (+ Modul Referensi V4)

```text
cerita-ai-studio-v5/
├── README.md                           # Panduan setup NVIDIA & daftar download ini
├── AGENTS.md                           # Peta utama studio (dibaca otomatis oleh Antigravity / Codex / Claude)
├── CLAUDE.md                           # Entrypoint otomatis untuk Claude Code CLI
├── .env.nvidia.example                 # Template konfigurasi PC Windows/Linux + NVIDIA RTX
├── .env.mac.example                    # Template konfigurasi Mac Apple Silicon
├── AUDIT-QC-CHECKLIST.md               # Checklist Audit Cerita + 3-Gerbang Produksi wajib sebelum rilis MP4
├── RULES-CERITA-SERIAL.md              # Panduan Penulisan Serial Anti-Plot-Hole (Grafik 2 Section, 5 Titik Balik, STORY-FACTS.json, Subteks)
├── RULES-VISUAL-3D-SINEMA.md           # 12 Pilar Film + EEVEE Raytracing + Kamera Organik + Anti Plek Ketiplek
├── RULES-SUARA-VOXCPM2.md              # Standar suara natural Indonesia + Whisper Auto-QC + True Peak MP4
├── RULES-HARDWARE-NVIDIA.md            # Standar anti-leak VRAM/SSD khusus GPU NVIDIA (NVENC + OptiX)
├── RULES-HARDWARE-MAC.md               # Standar keamanan hardware khusus Mac Apple Silicon
├── Peran/                              # 10 Persona divisi studio (Showrunner, Sutradara, Kamera, Animator3D, Suara, dll.)
├── Skills/tiktok-block3d-shorts/       # Skill produksi animasi vertikal 9:16
├── scripts/
│   ├── download_assets.py              # Downloader otomatis 1-klik 19 aset CC0 Poly Haven
│   └── check_nvidia_env.py             # Diagnostik 3 detik GPU NVIDIA, Blender, FFmpeg NVENC, Python CUDA
└── Studio/
    ├── Alat/                           # MESIN INTI WORKFLOW V5 (ANTI-MEMORY-LEAK)
    │   ├── render_multishot.py         # Render per-shot terisolasi + cache SHA-256 + puncak SSD <50 MB + NVENC/VideoToolbox
    │   ├── mux_subtitles_ffmpeg.py     # Pembakar subtitel 1-pass Pillow+FFmpeg + word highlight + True-Peak MP4 Gate
    │   ├── camera_rig_cinema.py        # 6 preset kamera organik (handheld breathing, snap-zoom, whip-pan, impact shake, parallax)
    │   ├── photoreal_eevee_mac.py      # Engine switcher EEVEE Raytracing / Cycles OptiX + loader PBR/HDRI/Model CC0
    │   ├── whisper_qc_and_words.py     # Whisper Auto-QC (coverage >= 0.85) + ekspor word_timestamps.json
    │   ├── build_master_rigs.py        # Builder & Library Linker Master Character `.blend` (100% konsisten lintas episode)
    │   ├── mixamo_nla_helper.py        # Retargeting Mixamo FBX & NLA Slotted Actions Blender 5.3.1
    │   └── render_guard.py             # Guard watchdog batas RAM/timeout proses render
    ├── V4-Reference-Modules/           # MODUL V4 TERBUKTI (12 Pilar Film + Rig Kelopak Mata/Mulut/Prop + Bibles)
    │   ├── cinema_12pillars_v4.py
    │   ├── rig_and_props_v3.py
    │   ├── CHOREOGRAPHY_BIBLE_V3.md
    │   └── VOICE_RD_REPORT.md
    ├── Assets-Animations/MIXAMO-DOWNLOAD-LIST.md
    ├── RunPod/                         # Kit opsional jika sewaktu-waktu butuh offload ke RunPod Cloud GPU
    └── Riset/                          # Perpustakaan riset pasar viral, kamera organik, & benchmark animasi global
```

---

## 5. Cara Mulai Bikin Episode Pertama Bersama AI Agent
Setelah `python scripts/check_nvidia_env.py` menunjukkan `[ OK ]`, buka folder repo ini di **Antigravity / Claude Code CLI / Codex CLI** lalu cukup ketik:

> *"Baca `AGENTS.md`, `.env`, `RULES-VISUAL-3D-SINEMA.md`, `RULES-SUARA-VOXCPM2.md`, `RULES-HARDWARE-NVIDIA.md`, dan `AUDIT-QC-CHECKLIST.md`. Aku pakai PC NVIDIA RTX. Buatkan 3 konsep cerita pendek vertikal 9:16 (45–55 detik) untuk Episode 1, lalu setelah kupilih satu, eksekusi penuh dengan Workflow V5 (Multi-Shot + Kamera Organik + Whisper Auto-QC + 1-Pass Subtitel FFmpeg NVENC)."*
