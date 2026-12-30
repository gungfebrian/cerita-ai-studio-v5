# AURA VIDEO — *"Jangan Bangunin Asep"* (Blender 5.3.1 Metal GPU · Full-HD `1080×1920`)

> [!IMPORTANT]
> **Engine Studio Resmi Naik Kelas ke Blender 5.3.1 (Apple Silicon Metal GPU)!**
> Hasil lama kalah **bukan** karena Mac M5-mu (Apple M5 24 GB justru kelas *workstation* CGI!), melainkan karena *engine* sebelumnya memakai **SceneKit primitif** tanpa *AgX tone-mapping*, *Compositor HDR Bloom/Streaks*, *Chromatic Aberration*, *Impact Frames*, *Shader Magma/Nebula/Fresnel Aura*, dan skala lanskap besar. Sekarang seluruh studio sudah memakai **Blender 5.3.1 EEVEE Metal**!

## Preview 12 Keyframe VFX Aura (`Blender 5.3.1 Metal EEVEE + AgX`)

![Contact Sheet 12 Keyframe — Jangan Bangunin Asep (Full-HD 1080x1920)](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/contact_sheet_aura_asep_12kf.png)

## Link Google Drive (`gunkfebrian@gmail.com`)

- **Folder `Aura-Video-Asep`:** https://drive.google.com/drive/folders/1-fOiKepmcCjiCRI7cEGnTWtkZuvwZE44
- **Video Final Full-HD (`65.79 dtk`, `69.7 MiB`, `1080×1920` 24fps, `-14.0 LUFS`):** [Aura-Video_Asep-Jangan-Bangunin_HD.mp4](https://drive.google.com/file/d/1DfbJa_CTqkFQc7dvcGgv0uzTphFUl6E_/view)
- **Dokumen Master `Aura-Video.md`:** [Aura-Video.md](https://drive.google.com/file/d/1aRJcqPL4U9mq7Qd7SSc3j85Z0uVH34VU/view)
- **Contact Sheet 12 Keyframe:** [contact_sheet_aura_12kf.png](https://drive.google.com/file/d/1naqMD8f91E6IKLKhwbBtFePXKEJsZ9o5/view)
- **Stem Musik 126 BPM Aura Phonk (`G# Phrygian`):** [aura_phonk_beat.wav](https://drive.google.com/file/d/16D8VVwuDT4m5gmXyUulCKO29Wdxn6yhE/view)

---

## Ringkasan Upgrade Engine, VFX & Audio (Reverse-Engineered dari `@idlemerchantrng`)

| Elemen | Implementasi Produksi Final (`Asep`) |
|---|---|
| **3D Engine & Color** | **Blender 5.3.1 native ARM64 Metal GPU** (`EEVEE Raytracing`, `16 samples`, `Motion Blur`, `Depth of Field`, **`AgX - Punchy`**). |
| **Compositor VFX** | **HDR Bloom** + **Anamorphic Streaks** + **Chromatic Aberration** (*Lens Dispersion* memuncak di setiap *bass drop*) + **2-Frame B&W Impact Frames** + **Camera Shake** prosedural. |
| **Dunia & 3 Bos Eskalasi** | Lembah ladang padi keemasan + pegunungan pinus + siluet menara desa + tumpukan jerami + **Kawah Awan Stratosfer**. Bos 1: **Pendekar Tanduk Emas** (pedang tertahan jerami + **Lingkaran Sihir 8-Penjuru Emas**); Bos 2: **Meteor Api Raksasa** (1 mata sian menyala + **Portal Galaksi Bintang**); Bos 3: **Raksasa Akhir Dunia** (Fresnel *golden rim aura* + mahkota matahari vs **1 jentikan jerami + Cincin Kejut Ganda**). |
| **Musik & 5 Suara Baru** | **126 BPM G# Phrygian Aura Phonk** original (portamento bass-lead, *sidechain pump*, 4 *silence-drop* sebelum *one-liner* dingin Asep, *4-beat heartbeat*) + **5 suara VoxCPM2-4bit Indonesia baru** (`Asep`, `Narator`, `Ujang`, `Pendekar`, `Raksasa` dengan *cavern pitch-drop reverb*). |
| **Tipografi & Loop** | **Georgia Bold Editorial Serif** (outline hitam + emas ALL-CAPS untuk teriakan bos + italic untuk Ujang, nol kotak gelap) + **Seamless Infinite Loop** (*"Dan itulah kenapa..."* → *"Di desa ini..."*). |

---

## Lokasi Aset Utama di Folder Studio Lokal

Seluruh aset disimpan rapi agar mudah diakses & dipakai ulang:
- **Dokumen Master:** [Aura-Video.md](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Aura-Video.md)
- **File Blender Master (Editable):** [Asep_Aura_Master.blend](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Blender/Asep_Aura_Master.blend)
- **Engine & Aset 3D/VFX:** [aura_assets.py](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Blender/aura_assets.py), [render_aura_video.py](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Blender/render_aura_video.py), [mux_serif_subtitles.swift](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Blender/mux_serif_subtitles.swift)
- **Audio, Lagu Phonk & Stem SFX:** [produce_aura_audio.py](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Audio/produce_aura_audio.py), [Aura_Asep_master.wav](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Audio/Aura_Asep_master.wav), [aura_phonk_beat.wav](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Audio/stems/aura_phonk_beat.wav)
- **Video Final Lokal:** [Aura-Video_Asep-Jangan-Bangunin_HD.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Output/Aura-Video_Asep-Jangan-Bangunin_HD.mp4)

---

## Cek Kesehatan Mac Final (Istirahat Penuh)

- **Proses Produksi Aktif:** **`0`** (*ZERO_ACTIVE_PRODUCTION_PROCESSES* — Blender, FFmpeg, VoxCPM bersih total).
- **RAM:** **70% bebas** · **Swap:** `7.07 GiB` (turun dari 10.1 GiB, *uptime* Mac 9 hari 2 jam — *reboot* 1× saat santai akan menolkan swap).
- **SSD:** **`79 GiB` bebas** (seluruh 1.579 frame PNG mentah ~3.4 GiB sudah otomatis dibersihkan pasca-encode).
- **CPU & Suhu:** Load `1.69 / 2.17 / 2.39`, **`No thermal warning`**, **`No performance warning`**.
