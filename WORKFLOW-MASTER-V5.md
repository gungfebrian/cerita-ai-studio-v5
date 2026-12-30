# CERITA-AI STUDIO · WORKFLOW MASTER MAP (V5.1)

**Sumber Kebenaran Tunggal (Single Source of Truth)** untuk seluruh arsitektur produksi animasi 3D vertikal 9:16 (`Apple Silicon M5 · Blender 5.3.1 EEVEE Raytracing` & lintas-platform `NVIDIA RTX`) — berlaku seragam bagi **Antigravity**, **Claude CLI**, dan **Codex/GPT**.

- **GitHub Cloud Mirror:** [`gungfebrian/cerita-ai-studio-v5`](https://github.com/gungfebrian/cerita-ai-studio-v5)
- **Notion Studio Cockpit:** [`Cerita-AI Studio`](https://app.notion.com/p/44570dcc5c038117b872dccb6a5b32d8)
- **Local Studio Root:** `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/`

---

## 1. End-to-End V5.1 Production Pipeline

```mermaid
flowchart LR
    S["1. STORY & SCRIPT\nRULES-CERITA-SERIAL.md\n5-Persona + Dopamine Loop"] --> A["2. VOICE & AUDIO\nRULES-SUARA-VOXCPM2.md\nVoxCPM2-4bit + Whisper >= 0.85"]
    A --> R["3. MASTER RIGS & 3D\ncharacter_registry.json (10 Rigs)\nZero Double-Lip + EEVEE RT"]
    R --> M["4. ISOLATED MULTI-SHOT\nrender_multishot.py (SHA-256)\nRAM 550-850 MB · 0% Leak"]
    M --> F["5. SUBTITLES & MASTER\nmux_subtitles_ffmpeg.py\nOCR-Safe · <= -1.5 dBTP"]
    F --> D["6. RELEASE & METRICS\nTikTok · Reels · Shorts\n-> 12.5m YT Full Movie"]
```

---

## 2. Core Entrypoints & Rulebooks (Root `Cerita-AI/`)

| File | Fungsi & Gate Wajib |
| :--- | :--- |
| **[`WORKFLOW-MASTER-V5.md`](WORKFLOW-MASTER-V5.md)** | Peta induk seluruh rulebook, 10 Master Rig, skrip `Studio/Alat/`, riset, arsip & produksi aktif |
| **[`AGENTS.md`](AGENTS.md)** | Peta meja produksi utama, pembagian peran 10 divisi, dan indeks film studio |
| **[`CLAUDE.md`](CLAUDE.md)** | Entrypoint ringkas wajib baca sebelum menjalankan sesi Claude CLI / Codex |
| **[`RULES-CERITA-SERIAL.md`](RULES-CERITA-SERIAL.md)** | Ending-First Architecture, `STORY-FACTS.json`, Audit 5 Plot Hole, **Section 8: Audit 5 Persona TikTok & Cascading 4-Step Dopamine Loop** |
| **[`RULES-VISUAL-3D-SINEMA.md`](RULES-VISUAL-3D-SINEMA.md)** | 12 Pilar Sinema Blender 5.3.1, EEVEE Raytracing CC0, Kamera Organik, Tempo-Only Reference, **Section 9: Zero Double-Lip & 10-Character Master Rig Vault** |
| **[`RULES-SUARA-VOXCPM2.md`](RULES-SUARA-VOXCPM2.md)** | Hybrid Studio Anchor (`edge-tts` → `VoxCPM2-4bit` 48 kHz), Whisper Auto-QC (`>= 0.85`), **Section 5: Flexible Gender/Role F0 Policy (`male/female/any`) & TikTok OCR-Safe Subtitles** |
| **[`RULES-HARDWARE-MAC.md`](RULES-HARDWARE-MAC.md)** | Hardware `h264_videotoolbox`, isolasi per-shot anti-RAM-leak, hemat TBW SSD (`< 50 MB` temp), dan batas SSD kosong `>= 15%` |

---

## 3. Studio Engine Tools (`Studio/Alat/`)

| Modul Python | Peran di Pipeline V5.1 |
| :--- | :--- |
| **[`Studio/Alat/render_multishot.py`](Studio/Alat/render_multishot.py)** | Orchestrator render per-shot terisolasi (`blender -b` per shot) + cache SHA-256 + auto-encode `h264_videotoolbox` + auto-delete frame mentah |
| **[`Studio/Alat/build_master_rigs.py`](Studio/Alat/build_master_rigs.py)** | Pembangun & penaut 10 Master Rig permanen + helper `set_master_mouth()` (Zero Double-Lip `hide_render=True` saat `v <= 0.025`) |
| **[`Studio/Alat/photoreal_eevee_mac.py`](Studio/Alat/photoreal_eevee_mac.py)** | Konfigurasi `BLENDER_EEVEE` Raytracing + Fast GI + 4 HDRI 2K + 6 PBR 2K + 5 Model Foliage CC0 dari `Studio/Assets-Photoreal/` |
| **[`Studio/Alat/camera_rig_cinema.py`](Studio/Alat/camera_rig_cinema.py)** | Kamera organik 0% beban GPU: 2-layer handheld breathing, *Snap-and-Settle* (`expo_out`/`back_out`), *impact shake*, dan *foreground parallax* |
| **[`Studio/Alat/whisper_qc_and_words.py`](Studio/Alat/whisper_qc_and_words.py)** | Gate otomatis `mlx-whisper` / `faster-whisper` (`coverage >= 0.85`) + ekspor `word_timestamps.json` untuk karaoke highlight |
| **[`Studio/Alat/mux_subtitles_ffmpeg.py`](Studio/Alat/mux_subtitles_ffmpeg.py)** | Pembakar subtitel 1-Pass Pillow PNG + FFmpeg Hardware + limiter `0.835` + verifikasi pasca-AAC `ebur128 True Peak <= -1.5 dBTP` |
| **[`Studio/Alat/mixamo_nla_helper.py`](Studio/Alat/mixamo_nla_helper.py)** | Impor & retargeting klip gerak Mixamo ke NLA strip pada armature Master Rig |
| **[`Studio/Alat/render_guard.py`](Studio/Alat/render_guard.py)** | Watchdog batas RSS RAM & timeout proses berat (3D & MLX) |

---

## 4. 10-Character Master Rig Vault (`Studio/Master-Rigs/`)

Konfigurasi lengkap & profil pitch tersimpan di **[`Studio/Master-Rigs/character_registry.json`](Studio/Master-Rigs/character_registry.json)**:

| # | ID | Blend File | Collection | Gender Profile | Peran & Preset Suara |
| :-: | :--- | :--- | :--- | :-: | :--- |
| 1 | `asep` | `Master_Asep.blend` | `CHAR_Asep` | `male` | Bang Asep Classic Cosmic / Cameo Pos Kopi 23:14 (`studio_asep.wav`) |
| 2 | `asep_jamet` | `Master_Asep_JametCool.blend` | `CHAR_AsepJamet` | `male` | Bang Asep V5 Jamet Cool — Comma Hair, Kacamata Cengdem, Kalung Perak |
| 3 | `dedi` | `Master_Dedi.blend` | `CHAR_Dedi` | `male` | Dedi — Best Friend / Sidekick Komedi (`studio_dedi.wav`) |
| 4 | `damar` | `Master_Damar.blend` | `CHAR_Damar` | `male` | Damar (27) — Protagonis SB01 (`Hyunsu`, `+10%`, `-8Hz`) |
| 5 | `aris` | `Master_Aris.blend` | `CHAR_Aris` | `male` | Om Aris (49) — Antagonis SB01 (`Brian`, `+20%`, `-10Hz`) |
| 6 | `bagas` | `Master_Bagas.blend` | `CHAR_Bagas` | `male` | Bagas (28) — Sepupu Bermuka Dua SB01 (`William`, `+12%`, `+4Hz`) |
| 7 | `hendra` | `Master_Hendra.blend` | `CHAR_Hendra` | `male` | Pak Hendra (52) — Kepala Montir SB01 (`Andrew`, `+8%`, `-10Hz`) |
| 8 | `ibu` | `Master_Ibu.blend` | `CHAR_Ibu` | `female` | Ibu Damar / Wanita Paruh Baya (`Ava`, `+6%`, `-4Hz`) |
| 9 | `sari` | `Master_Sari.blend` | `CHAR_Sari` | `female` | Sari — Wanita Muda Drama/Komedi (`Emma`, `+12%`, `+2Hz`) |
| 10 | `alien_cmd` | `Master_AlienCmd.blend` | `CHAR_AlienCmd` | `any` | Alien Commander / Sci-Fi Boss (F0 bebas `40–500 Hz`) |

---

## 5. Research Library (`Studio/Riset/`) & Agent Roles (`Skills/`, `Peran/`)

- **Riset Viral, Kamera & Pasar:**
  - [`Studio/Riset/TINTA-HITAM-16PART-ESSENCE-BREAKDOWN.md`](Studio/Riset/TINTA-HITAM-16PART-ESSENCE-BREAKDOWN.md) — Bedah retensi 16-part serial drama viral Indonesia
  - [`Studio/Riset/RINSLY-CAMERA-AND-MOTION-BREAKDOWN.md`](Studio/Riset/RINSLY-CAMERA-AND-MOTION-BREAKDOWN.md) — Bedah kamera organik, *snap-and-settle*, dan *parallax*
  - [`Studio/Riset/MARKET-RESEARCH-SERIAL-SECTION-B.md`](Studio/Riset/MARKET-RESEARCH-SERIAL-SECTION-B.md) — Riset pasar & strategi monetisasi Serial Section B + YT Long-Form
  - [`Studio/Riset/GLOBAL-3D-AI-EPISODIC-ANIMATION-BENCHMARK.md`](Studio/Riset/GLOBAL-3D-AI-EPISODIC-ANIMATION-BENCHMARK.md) · [`Studio/Riset/MAC-M5-PHOTOREAL-3D-RESEARCH.md`](Studio/Riset/MAC-M5-PHOTOREAL-3D-RESEARCH.md)
  - [`Studio/Riset/Viral.md`](Studio/Riset/Viral.md) · [`Studio/Riset/Market.md`](Studio/Riset/Market.md) · [`Studio/Riset/Suara-Indonesia.md`](Studio/Riset/Suara-Indonesia.md)
  - [`Studio/Riset/Deep-Research/00-MASTER-RESEARCH-SYNTHESIS.md`](Studio/Riset/Deep-Research/00-MASTER-RESEARCH-SYNTHESIS.md) (6 paper fondasi sinematografi, lighting, psikologi adiksi, karakter, suara & persona)
- **Skills & 10 Peran Kru (`Skills/` & `Peran/`):**
  - [`Skills/tiktok-block3d-shorts/SKILL.md`](Skills/tiktok-block3d-shorts/SKILL.md)
  - `Peran/`: `Showrunner.md`, `Sutradara.md`, `Penulis.md`, `Hook.md`, `Kamera.md`, `Animator3D.md`, `Suara.md`, `Editor.md`, `Filmmaker.md`, `Copywriter.md`

---

## 6. Archived Session Delivery Artifacts (`Studio/Artifacts-Archive/`)

Seluruh laporan evolusi studio dan contact sheet QC visual dari sesi riset & produksi terdahulu kini tersimpan permanen di `Studio/Artifacts-Archive/`:
- **Bang Asep Cosmic Aura (V1 → V4 Cinema-12):** `aura_video_asep_delivery.md`, `aura_video_v2_delivery.md`, `aura_video_v3_delivery.md`, `aura_video_v4_cinema12_delivery.md` + `contact_sheet_aura_v4_12kf.png`, `final_mp4_v4_subtitled_12up.png`
- **Trilogi Empat Menit V5 HD & Lookdev:** `trilogi_empat_menit_v5_hd.md`, `lookdev_and_voice_audition.md`, `demo30s_v3_delivery.md` + `contact_sheet_trilogi_v5_e01.png`, `e02.png`, `e03.png`
- **StyleLab 4 Artstyles & Market Test Pack:** `stylelab_drive_and_health.md`, `market_test_4films_pack.md`, `film03_e01_delivery.md` + `stylelab_4styles_contact_sheet.png`

---

## 7. Active Productions (Sprint Saat Ini)

| Section / IP | Folder Lokal | Artefak Kunci | Status |
| :--- | :--- | :--- | :--- |
| **Section B · Serial #01: Tanda Tangan Hari Jumat (10 Part)** | `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/` | `STORY-BIBLE.md`, `STORY-FACTS.json`, `STORY-AUDIT-QC.md`, `Naskah-P01..P04.md`, `P01..P04_shots_and_beats_contract.json`, `Part-01/`..`Part-03/` | P01 Revisi V1.1 · P02–P03 Render Queue · P04 Script Ready |
| **Section A · Bang Asep Ep 3 (Jamet Cool): Mimpi Demam Jam Tiga Sore** | `Aura-Video/Episode-03-Mimpi-Demam/` | `Naskah-E03-MimpiDemam.md`, `E03_MimpiDemam_shots_and_beats_contract.json`, `Audio/`, `Blender/shots/render_sh01..08.py` | Queued Sequential Render V5.1 |
