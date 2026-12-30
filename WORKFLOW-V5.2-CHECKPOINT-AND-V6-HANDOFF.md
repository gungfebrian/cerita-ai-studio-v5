# CERITA-AI · MASTER CHECKPOINT V5.2 & ARSITEKTUR HANDOFF MENUJU V6

**Tanggal Checkpoint:** 30 Desember 2026 (`08:00 WIB`)  
**Tujuan Dokumen:** Backup memori utuh lintas sesi (*Context-Compaction Proof*) untuk **Antigravity, GPT/Codex (pembuat V6), dan Claude CLI** — merangkum seluruh progres nyata, lokasi aset/database, hukum produksi yang dilarang regresi, serta spesifikasi transisi **Workflow V5.1/V5.2 → Workflow V6**.

> **PERINGATAN OPERASIONAL SAAT INI:** Jika antrean render `Claude CLI` (`Part-01 V1.1 -> Part-02 -> Part-03 -> Asep Ep 3 Mimpi Demam`) masih berjalan di Mac (`ps -axo pid,command | grep render_multishot`), **JANGAN menimpa `Studio/Alat/render_multishot.py` di tengah jalan!** Tulis kode V6 secara modular atau terapkan setelah batch aktif selesai agar tidak memutus antrean yang sedang jalan.

---

## 1. Peta Lokasi Ekosistem Studio (Single Source of Truth)

| Sistem | Lokasi / URL Resmi | Fungsi Utama |
| :--- | :--- | :--- |
| **Root Studio Lokal (Mac M5 · 24 GB RAM)** | `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/` | Folder induk seluruh skrip, aset CC0, Master Rigs, dan episode. |
| **Indeks Arsitektur V5.1** | `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/WORKFLOW-MASTER-V5.md` | Peta lengkap seluruh `RULES-*.md`, `Studio/Alat/*.py`, dan folder riset. |
| **Notion Bento Cockpit (Home)** | `https://app.notion.com/p/44570dcc5c038117b872dccb6a5b32d8` | Dashboard eksekutif (`What Next -> In Progress -> Done`), Gallery 3D, Chart, & Metrik. |
| **Notion Workflow & Artifacts Vault** | `https://app.notion.com/p/44670dcc5c03811086fed9f5ae782afa` | Indeks klik langsung seluruh dokumen aturan, riset, dan 10 laporan artefak V1–V5. |
| **Notion DB: Video Pipeline** | `https://app.notion.com/p/44570dcc5c0381ad884bee7ab0fdf5ea` (`collection://44570dcc-5c03-81fb-ac96-000b0e5f65a1`) | 16 kartu produksi (`SB01 Part 1–10`, `Full Movie YT`, `Bang Asep Ep 1–3`, `Empat Menit`). |
| **Notion DB: Viral Metrics** | `https://app.notion.com/p/44570dcc5c0381d18ef3ce004288faae` (`collection://44570dcc-5c03-8147-b3ae-000b7a62d774`) | Tracking *Views*, *3s Hook Hold %*, *Completion Rate %*, *Saves/Shares*, & *Verdict*. |
| **GitHub Cloud Mirror (V5.1)** | `https://github.com/gungfebrian/cerita-ai-studio-v5` (lokal: `/Users/gung/.gemini/antigravity/scratch/cerita-ai-studio-v5`) | Backup lintas platform (Mac Apple Silicon + PC NVIDIA RTX). |

---

## 2. Status Produksi Konten Terkini (30 Desember 2026)

### A. Section B — Serial Thriller Berkelanjutan #01: *"Tanda Tangan Hari Jumat"* (10 Part → 12,5m YouTube Movie)
- **Folder:** `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/`
- **Dokumen Terkunci:** `STORY-BIBLE.md` (3 lapis *plot twist*: pengkhianatan sepupu Bagas → jebakan Pasal 18 KUHD + saksi Bang Asep `23:14` → *final callback twist* baki printer sengaja diisi tepat 3 lembar kertas), `STORY-FACTS.json`, `CHOREOGRAPHY-BIBLE-SB01.md`.
- **Status Episode:**
  - **`Part 1` (*Jangan Hentikan Orang Serakah*):** Render V1 selesai (`84,4 dtk`); sedang menyelesaikan **V1.1 Patch** (perbaikan pitch suara Bagas dari `+70Hz` ke `+4Hz`, penghapusan bug 2 bibir bertumpuk, perbaikan teks `L02/L06/L12/L14` & tekstur `e-Faktur`).
  - **`Part 2` (*Sarapan dari Pengkhianat*):** Naskah & kontrak 8-shot lulus Audit 5 Persona + dilengkapi **Flashback Match-Cut Hari Pemakaman (`00:00–00:02.8`)** (tepukan bahu di makam hujan → *match-cut* ke meja makan bubur + HP chat `Ayah` di kolong meja). Masuk antrean render berurutan `#2`.
  - **`Part 3` (*Saksi Jam Sebelas Malam — Cameo Bang Asep*):** Naskah & kontrak 9-shot lulus Audit 5 Persona (HP bekas di tiang pos kopi Asep untuk menjaga tabung gas & galon + skakmat 2 arah rekening uang curian dibekukan sementara kredit Rp 1,4 M menyita rumah pribadi Om Aris). Masuk antrean render berurutan `#3`.
  - **`Part 4` (*Air Mata di Depan Makam*):** Naskah & kontrak 8-shot sudah lulus Audit 5 Persona; siap masuk batch berikutnya.
  - **`Part 5 – Part 10`:** Kerangka cerita (*beat sheet*) sudah dikunci penuh di `STORY-BIBLE.md` (0% `"lalu"`, 100% `"karena itu / tetapi"`).

### B. Section A — Komedi Tuntas + Seamless Loop (*Bang Asep Universe*)
- **`Bang Asep Ep 1 (V4 Cinema-12)`:** Selesai & siap posting (`Aura-Video/Output-V4/`).
- **`Bang Asep Ep 2 (Juru Parkir Semesta)`:** Selesai dirender Claude (`55 MB` di `Aura-Video/Episode-02/Output/`), menunggu audit cepat True Peak & bibir sebelum upload.
- **`Bang Asep Ep 3 (V5 Jamet Cool — Mimpi Demam Jam Tiga Sore)`:** Naskah & kontrak 8-shot V5 sudah di-*approve* user di `Aura-Video/Episode-03-Mimpi-Demam/` (redesain **Asep Jamet Cool**: *comma hair* belah tengah + kacamata hitam *cengdem* turun di hidung + kalung rantai perak + HP retak diikat karet gelang kuning + kosakata tongkrongan +62 `"bangsat"`, `"anjir"`, `"ketolak pinjol"`, `"ilmu padi"` dengan subtitel aman OCR `[b*ngsat]` + Bass Drop `true_aura_super_slowed_in_this_town.wav`). Masuk antrean render berurutan `#4`.

---

## 3. Hukum Emas V5.1 yang WAJIB Dipertahankan di V6 (Dilarang Regresi!)

Setiap upgrade ke **Workflow V6** WAJIB mempertahankan 5 fondasi yang sudah terbukti menyelamatkan kualitas & umur Mac ini:

1. **Hardware Protection Guardrails (`RULES-HARDWARE-MAC.md`):**
   - Proses `blender --background` **wajib terpisah per shot** (`0%` *memory leak* lintas shot; RAM Blender terbukti stabil di `550–850 MB`).
   - Frame perantara `JPEG q=96` langsung di-encode via hardware Apple (`h264_videotoolbox -allow_sw 0`) dan dihapus setelah shot jadi `.mp4` (puncak SSD sementara `< 50 MB`).
   - Subtitel 1-pass memakai strip PNG Pillow + `ffmpeg` overlay (`mux_subtitles_ffmpeg.py` — **dilarang** menghidupkan kembali renderer Swift per-frame!).
   - Eksekusi antrean **1-by-1 berurutan** (`caffeinate -i` + `render_guard.py --rss-mib 2560 --min-free-gib 25` + `mx.clear_cache()` di VoxCPM2).
2. **Zero Double-Lip Bug — HAPUS TOTAL BIBIR SCULPTURE KAKU, PAKAI 1 MULUT ANIMASI TUNGGAL (`RULES-VISUAL-3D-SINEMA.md` §9):**
   - **Akar Masalah Sebenarnya:** Mesh kepala bawaan KayKit (`Protagonist_A/B.glb`) memiliki **pahatan (sculpture) lekuk senyum miring kaku yang tidak bisa bergerak** di geometri wajahnya. Itu membuat karakter tampak selalu nyengir kaku meski sedang sedih/marah, dan meninggalkan bekas garis ganda di pipi saat mulut bicara dipasang!
   - **Aturan Wajib V6 (100% Unified Single Animated Mouth):**
     1. **HAPUS / RATAKAN 100% BIBIR SCULPTURE BAWAAN GLB:** Sebelum memasang mulut, jalankan perataan permukaan (*surface projection / Laplacian smooth* + *normal recalculation*) pada area mulut depan mesh `Head` (`1.30 < z < 1.49, y < -0.34, |x| < 0.23`) sampai kulit area mulut **100% mulus rata menyatu dengan pipi & dagu** (nol lekukan bibir patung!).
     2. **GUNAKAN HANYA 1 MULUT TUNGGAL (Mulut Flat/Stylized Animasi yang Bisa Terbuka & Tertutup):** Baik saat **diam** maupun **bicara**, karakter memakai mulut animasi yang sama (jangan di-`hide_render` balik ke bibir patung!). Saat diam (`v <= 0.025`), mulut animasi menutup rapat menjadi **1 garis bibir flat/matte bersih** (rongga dalam/gigi/lidah tertutup rapat, warna garis bibir `skin_color * 0.58, roughness = 0.85` tanpa kilap plastik, dan sudutnya bisa melengkung `Grief/Anger/Neutral/Smirk`). Saat bicara (`v > 0.025`), mulut yang sama membuka mulus memperlihatkan rongga gelap, gigi atas, dan lidah mengikuti `B/M/P` + `spectral_visemes`!
3. **Flexible Gender/Role Voice Gate & MP4 True-Peak Gate (`RULES-SUARA-VOXCPM2.md` §5):**
   - Kebijakan F0 harus **fleksibel sesuai profil peran** (JANGAN kaku menolak karakter wanita/monster!):
     - `male`: `80–185 Hz` (anchor pitch `-16Hz..+8Hz` — mencegah bug `+70Hz` chipmunk pada pria normal).
     - `female`: `155–315 Hz` (`AvaMultilingualNeural` / `EmmaMultilingualNeural`).
     - `any` (*default fleksibel*): `40–500 Hz` bebas untuk monster, objek mimpi demam, anak kecil, atau efek komedi.
   - Kontrak TTS: `0%` tanda `...`, `0%` `ALL-CAPS`, akronim ditulis fonetik Indonesia (`"si si tivi"`, `"waifi"`), kata kasar utuh di `tts_text` namun tersensor aman OCR di `sub_id` (`[b*ngsat]`, `[anj*ng]`).
   - Wajib lolos **Whisper Auto-QC (`cov >= 0.85`)** dan **Post-Encode MP4 `True Peak <= -1.5 dBTP`** (`alimiter=limit=0.835` + `aac_at 320k`).
4. **Zona Aman Properti Chekhov & Kamera Organik:**
   - Properti bukti penting wajib di **`220 < Y_screen < 1180 px`** (bebas dari header atas & subtitel bawah `Y = 1300–1640 px`).
   - Kamera wajib memakai `Studio/Alat/camera_rig_cinema.py` (2-layer *handheld breathing* + *Snap-and-Settle* + *foreground parallax*).
5. **Gerbang Sutradara: Audit 5 Persona TikTok + Cascading Dopamine Loop (`RULES-CERITA-SERIAL.md` §8):**
   - Setiap naskah wajib lulus `P1 Cold FYP Jam 1 Malam` (6 detik awal jelas tanpa nonton part sebelumnya), `P2 Anti-Jargon`, `P3 Detektif Komentar +62`, `P4 Cascading Head Fakes` (1 *Head Fake `A -> B` + Re-Hook* tiap 15–20 detik), dan `P5 Emosi/Humor Shareable`.

---

## 4. Blueprint Upgrade V5.2 → V6 (Panduan Resmi untuk GPT / Codex yang Membangun V6)

Berdasarkan evaluasi gabungan audit V5 & keputusan arsitektur studio, berikut **4 fitur yang WAJIB dibangun di V6** serta **1 jebakan *over-engineering* yang WAJIB dihindari**:

```mermaid
flowchart LR
    A["Naskah Lulus 5 Persona"] --> B["VoxCPM2 + Whisper QC\n+ Flexible Gender F0"]
    B --> C["Render Planner V6 (--plan)\nShot-Local Frame + Slice Hash"]
    C --> D{"Episode / Rig Baru?"}
    D -->|"Ya"| E["Fast Animatic (--preview)\n360x640 · 12 fps · ~2.5 Menit"]
    E --> F{"QC Gerak & Bibir OK?"}
    F -->|"Revisi Shot X"| C
    F -->|"OK"| G["Render Final 1080x1920\nHash-Verified Frame Resume"]
    D -->|"Reuse Set & Rig"| G
    G --> H["1-Pass Pillow Subtitle Mux\n+ MP4 True Peak <= -1.5 dBTP"]
```

### A. 4 Upgrade Inti yang Disetujui Masuk V6:
1. **Smart Per-Shot Slice Cache + *Shot-Local Frames (`1..N`)* (Prioritas #1):**
   - **Masalah V5.1:** `shots_manifest.json` masih memakai nomor frame kumulatif global (`1..2025`) dan nge-*hash* seluruh file `timeline.json` & `lipsync.csv`. Saat dialog di `Sh02` berubah `0,8 detik`, semua shot `Sh03..Sh08` ikut hangus cache-nya karena `start_frame` bergeser!
   - **Spesifikasi V6:** Setiap shot dirender dalam **koordinat frame lokal (`1 .. duration_frames`)**. Hash SHA-256 suatu shot **HANYA** menghitung: *(a)* kode skrip shot tersebut, *(b)* `duration_frames` shot tersebut, *(c)* slice baris `lipsync` khusus karakter yang aktif di shot tersebut, dan *(d)* parameter kamera/lighting shot tersebut.
   - **Hasil:** Ubah teks subtitel / volume musik = **`0` shot dirender ulang (`5 detik`)**. Ubah dialog `Sh02` = **murni `Sh02` saja yang dirender ulang (`~8 menit`, hemat `90%` waktu)**.
2. **Hash-Verified Per-Frame Resume (Prioritas #2):**
   - **Masalah V5.1:** `shutil.rmtree(tmp_frames)` selalu menghapus folder `_tmp_ShXX_frames` di awal shot. Jika render terputus di frame `340/352`, progres shot itu hilang.
   - **Spesifikasi V6:** Simpan `shot_hash` di `tmp_frames/.hash`. Jika saat mulai ulang `.hash == shot_hash`, pertahankan file `frame_XXXX.jpg` yang valid (`> 5 KB`), cari frame pertama yang belum ada, dan jalankan Blender hanya untuk `first_missing_frame .. duration_frames`. Tetap hapus `tmp_frames` segera sesudah `ShXX.mp4` berhasil di-encode!
3. **Fast 3-Minute Moving Animatic (`--preview`) (Prioritas #3):**
   - Tambahkan mode `--preview` pada orchestrator render: resolusi `360×640`, **`12 fps` (`frame_step = 2`)**, `taa_render_samples = 4`, `use_raytracing = False`, langsung di-*mux* sementara dengan `master.wav` menjadi `Output/QC/*_animatic_preview.mp4` dalam **`~2,5–3 menit`**. Digunakan wajib saat menguji karakter/set baru agar gerakan bibir, *blocking* tangan, dan kamera terverifikasi sebelum komit render 1080p 60 menit.
4. **Automatic Render Planner (`--plan` / Pre-Flight Diff Table) (Prioritas #4):**
   - Sebelum menyalakan Blender, cetak tabel rencana eksekusi per shot (`REUSE [cache hit]` vs `RENDER [alasan spesifik: script / duration / lipsync / env changed]`) lengkap jumlah shot yang akan dirender dan estimasi menit berdasarkan kecepatan rata-rata `~2,1 dtk/frame`.

### B. 1 Batasan Penting (JANGAN Over-Engineer Folder Versi Engine!):
- **WAJIB dilakukan:** Keluarkan modul inti bersama (`sb01_core.py`, pembuat panggung `SET A..E`, helper rig) dari folder `Part-01/Blender/` ke folder bersama seperti `Studio/Engine/` atau `Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Shared/`, serta tautkan karakter dari `Studio/Master-Rigs/*.blend` supaya `Part-02` dan `Part-03` tidak bergantung silang ke folder `Part-01`.
- **JANGAN dilakukan:** **Dilarang membuat banyak duplikat folder `Studio/Engine/v1.0/`, `v1.1/`, `v1.2/` di disk!** Memiliki banyak salinan kode engine membuat AI boros token membaca banyak versi dan mencegah perbaikan bug universal (seperti *Zero Double-Lip*) otomatis menyehatkan semua episode. Gunakan **1 folder Engine kanonik terbaru** (riwayat versi cukup dijaga oleh Git commit/tag di repo `cerita-ai-studio-v5`), sementara klip MP4 di `_shots_cache/` sudah otomatis melindungi episode lama yang selesai.

---

## Status uji V6 · 30 Desember 2026

[Aturan visual §9 A.1](RULES-VISUAL-3D-SINEMA.md) berlaku untuk adaptasi karakter. Lengan panjang Damar dan lengan pendek Bagas sudah diuji pada 360 frame gerak benchmark, mencakup 318 frame Damar dan 42 frame Bagas. Lihat [laporan per shot](Studio/Engine-V6-Lab/Output/QC/sleeves/validation.json). MP4 15 detik sebelumnya mendahului revisi lengan. Uji ini belum mencakup seluruh Part 02.

- Benchmark memakai GLB dan mengatur Bagas sebagai satu-satunya pembicara. Sebelum Part 02, hubungkan pembicara ke timeline, uji dialog Damar dan sesuaikan Pak Hendra dengan wearpack, kumis dan karakter suaranya. Jangan memakai profil Damar untuk tokoh baru.
- Sepuluh nama di registry adalah daftar target. Saat audit, hanya file master Asep klasik, Dedi dan AlienCmd yang tersedia. Ketiganya belum menjalani uji V6 ini. Om Aris, Hendra, Ibu, Sari dan Asep Jamet juga belum diuji di V6.
- Periksa file, kostum, dialog, ekspresi dan kontak tiap pemeran sebelum adopsi per episode. Pertahankan V5 aktif sampai preview episode V6 disetujui.

## 5. Spesifikasi Character Animation & Physical Interaction V6 (Scoped High-ROI vs Jebakan Over-Engineering)

Hasil bedah struktur `Protagonist_A/B.glb` (`23 joints`, tangan vinyl tanpa tulang jari, tanpa *blendshape* bawaan) dan `sb01_core.py` menunjukkan bahwa peningkatan kualitas akting V6 WAJIB dikerjakan di **folder sandbox terisolasi `Studio/Engine-V6-Lab/`** dengan **Uji Benchmark 15 Detik** lebih dulu sebelum menggantikan pipeline produksi utama.

### A. 6 Pilar Wajib Character Animation, Jari Chibi & Emosi V6 (RESMI DI-ACC PRODUCER!):
1. **WAJIB JARI CHIBI BERUAS (`class Grip` — DILARANG HAPUS JARI / DILARANG BALIK KE MITTEN BULAT!):**
   - Gunakan sistem telapak + 3 jari beruas + jempol kapsul (`class Grip` yang sudah terbukti `0/134` clipping di `/Users/gung/Documents/Codex/2026-12-30/lia/work/V6/Engine/acting.py`) sebagai **standar default seluruh karakter utama**!
   - Polesan wajib pada `Grip`: skala telapak/jari proporsional (`~0.93x`), *natural relaxed curl* (`rest ≈ 0.48`) saat berdiri/jalan (`grip == 0`) agar jari tidak lurus kaku di wide shot. Gunakan kain yang menyatu mengikuti siku dan pergelangan. Hapus manset lepas. Ikuti §9 A.1 untuk lengan dan ekspresi netral.
2. **EMOSI WAJAH, TATAPAN MATA & ALIS HIDUP PENUH (`Face` + `character_acting.py`):**
   - **Independent Eye Gaze (`GazeX`, `GazeZ`) & Blinking:** Bola mata hitam bergerak independen (*eye-dart* & *eye-lead* 3–5 frame sebelum kepala menoleh) + kedipan natural.
   - **Full Emotional Brow & Expression Shapes (`Surprise`, `Focus`, `Grief`, `Resolve`, `Anger`, `Smirk`):** Menggerakkan *mesh island* Alis Kiri & Kanan secara independen (asimetris saat curiga/licik, naik saat kaget, mengernyit turun saat sedih/marah/tekad dingin) tanpa merobek tekstur UV wajah!
   - **Audio-Driven Unified Single Mouth (HAPUS Bibir Sculpture Kaku + Pakai 1 Mulut Flat Ekspresif):** Ratakan 100% lekuk pahatan bibir kaku bawaan mesh `Head` KayKit sampai mulus seperti kulit pipi! Gunakan **1 mulut animasi flat/stylized tunggal** sepanjang waktu: saat diam menutup jadi garis bibir flat matte bersih yang ekspresif (`Neutral / Grief / Anger / Smirk` tanpa kilap plastik), dan saat bicara membuka mulus (`B/M/P` closure + `wide/narrow` spectral viseme)!
3. **Bahasa Tubuh Emosional & Spring-Damper Dynamics (`Motion` / `mechanics.py`):**
   - Kurva emosi fisik berbasis *damped second-order spring* (`startle` kaget, `tension` bahu menegang, `breath` napas yang otomatis tertahan saat momen tegang, `glance` tolehan kepala susulan, serta goyangan sekunder rambut/kalung).
4. **Object-Driven Contact & Return-Spring Constraints (`grip_socket` / `hinge_spring`):**
   - Objek (gagang pintu, HP di kolong meja, pena materai, kacamata cengdem Asep, cangkir) mengendalikan target kontak tangan & jari; saat dilepas objek memantul kembali dengan pegas teredam.
5. **Foot-Planting & Weight Shift (`foot_plant`):**
   - Penguncian tumpuan kaki saat melangkah/berbelok (`foot-slip < 0.01 m`) + pemindahan berat pinggul/bahu alami.
6. **Deterministic Motion Validator + Smart Orchestrator V6 (`render_orchestrator_v6.py`):**
   - Gate otomatis sebelum render (`IK miss`, `contact clipping = 0`, `foot-slip`, `quaternion jump`, `closed-mouth check`) + **Shot-Local Frames (`1..N`) Slice Cache** + **Frame Resume (`.hash`)** + **`--plan`** + **`--preview` (360×640, 12 fps)**.

### B. 2 Batasan Anti-Over-Engineering di V6:
1. **Ringkas dalam 5 Modul Bersih di `Studio/Engine-V6-Lab/` (kemudian dipromosikan jadi engine utama V6):** Jangan pecah menjadi 17+ file kecil agar hemat konteks token AI.
2. **Satu Engine V6 Kanonik (Tanpa Duplikat Folder `v1.0/v1.1`):** Gunakan Git untuk riwayat versi; semua episode baru (`SB01 Part 2, 3, 4` dst. & `Asep Ep 3 Mimpi Demam`) memakai **Engine V6 Penuh (Jari Chibi + Emosi Wajah + Smart Cache)**.

