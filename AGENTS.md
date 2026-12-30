# Cerita AI · Meja produksi

**Baca file ini sebelum bekerja.** Bahasa karya dan komunikasi dengan kru adalah bahasa Indonesia. Mulai dari permintaan Gung, pilih tugas terkecil yang menyelesaikannya, lalu buka hanya panduan peran dan materi yang diperlukan. Instruksi terbaru dari Gung menentukan arah kreatif.

## Aturan Wajib Studio (Hasil Riset & Audit Produksi — Berlaku untuk SEMUA Film & SEMUA Agent)
Sebelum membuat naskah, audio, shader, atau render film baru, **WAJIB** membaca **[WORKFLOW-MASTER-V5.md](WORKFLOW-MASTER-V5.md)** (peta induk seluruh file, rig, alat & produksi aktif) dan **`.env`** di root `Cerita-AI/`, serta mematuhi 5 buku aturan utama ini (berlaku seragam untuk **Antigravity**, **Codex/GPT**, maupun **Claude**):
1. **[RULES-CERITA-SERIAL.md](RULES-CERITA-SERIAL.md)** — **Aturan Penulisan Cerita Anti-Plot-Hole & Gerbang Sutradara (Section 8: Audit 5 Persona TikTok + *Cascading Dopamine Loop* tiap 15–20 dtk):** kunci akhir & kesan akhir dulu, Peta Hubungan Tokoh terikat 1 peristiwa masa lalu, 5 Titik Balik tersambung *"karena itu / tetapi"*, `STORY-FACTS.json`, subteks dialog, Audit 5 Jenis *Plot Hole* + 9-Poin Gerbang Cerita, dan wajib lulus 5/5 Persona TikTok sebelum render.
2. **[RULES-SUARA-VOXCPM2.md](RULES-SUARA-VOXCPM2.md)** — Standar `VoxCPM2-4bit` 48 kHz + Hybrid Studio Anchor, **larangan `...` & ALL-CAPS di input TTS**, **Kebijakan Pitch Fleksibel Gender/Peran (`male: 80–185 Hz`, `female: 155–315 Hz`, `any: 40–500 Hz`)**, **Subtitel OCR-Safe TikTok (`tts_text` vs `sub_id` `[b*ngsat]`)**, **Whisper Auto-QC (`Studio/Alat/whisper_qc_and_words.py`)**, `-15.0 LUFS` & True Peak MP4 pasca-AAC ≤ `-1.5 dBTP`.
3. **[RULES-VISUAL-3D-SINEMA.md](RULES-VISUAL-3D-SINEMA.md)** — Standar **12 Pilar Film + Blender 5.3.1 `BLENDER_EEVEE` Raytracing (`use_raytracing = True`, Fast GI) di Mac M5** memakai pustaka CC0 **`Studio/Assets-Photoreal/`** & modul **`Studio/Alat/photoreal_eevee_mac.py`**, **Zero Double-Lip Bug & 10-Character Master Rig Vault ([`Studio/Master-Rigs/character_registry.json`](Studio/Master-Rigs/character_registry.json))**, **kamera organik anti-kaku (`Studio/Alat/camera_rig_cinema.py`)**, variasi sudut kamera, properti *foreshadowing* di luar zona subtitel (`Y < 1200`), kontras siluet karakter gelap, dan **Aturan Referensi Tempo-Only (Anti Plek Ketiplek)**.
4. **[RULES-HARDWARE-MAC.md](RULES-HARDWARE-MAC.md)** — **Workflow V5 Anti-Memory-Leak:** WAJIB pecah episode menjadi **Multi-Shot terisolasi (`Studio/Alat/render_multishot.py`, cache SHA-256 per shot, puncak SSD <50 MB)**, tautkan karakter dari **`Studio/Master-Rigs/*.blend`** (`build_master_rigs.py` + `mixamo_nla_helper.py`), dan bakar subtitel lewat **1-Pass Pillow+FFmpeg (`Studio/Alat/mux_subtitles_ffmpeg.py`, nol Swift frame-by-frame, True Peak MP4 ≤ `-1.5 dBTP`)**.
5. **[Studio/RunPod/RUNPOD-SOP.md](Studio/RunPod/RUNPOD-SOP.md)** — **Opsional (Default OFF di `.env`: `RUNPOD_ENABLED=0`):** Hanya aktif bila user menyalakan `RUNPOD_ENABLED=1` dan mengisi `Studio/RunPod/runpod.env`; jika tidak aktif, gunakan **Mac M5 `BLENDER_EEVEE` Raytracing** sesuai `.env`. **DILARANG mencetak/mengunggah `Studio/RunPod/runpod.env`.**

## Eksperimen Uji Pasar 3 Film Baru (1 Episode Per Film · Tema & Suara Berbeda)

| Prioritas | Film & Folder | Genre & Tujuan Uji Pasar | Tokoh & Suara Baru | Naskah Ep 1 (`director-md/1.0`) | Status |
|---|---|---|---|---|---|
| **#1 UTAMA** | **03 · Talangin Dulu Ya** (`03-Talangin-Dulu-Ya/`) | **Komedi Rant Monolog Batin ↔ Dialog Basa-Basi** (`gue-lo`, *raw profanity* + opsi *bleep* aman algo; uji *tag-temen* siang hari) | Dika (26M) & Rafi (27M) · [Casting](03-Talangin-Dulu-Ya/Cerita-dan-Casting.md) | [E01 · Temen Gue Ngaku Bokek](03-Talangin-Dulu-Ya/E01/Naskah-E01.md) | **Selesai** ([RAW](03-Talangin-Dulu-Ya/E01/Output/F03-E01-Talangin-Dulu-Ya-RAW.mp4) · [BLEEP-FYP](03-Talangin-Dulu-Ya/E01/Output/F03-E01-Talangin-Dulu-Ya-BLEEP-FYP.mp4)) |
| **#2** | **04 · Struk Terakhir** (`04-Struk-Terakhir/`) | **Thriller Pengkhianatan & Karma Kantor** (bukti struk `Rp 18,5 Jt` vs `Rp 2,5 Jt`; uji debat komentar & binge Ep 2) | Bu Wulan (39F) & Raka (26M) · [Casting](04-Struk-Terakhir/Cerita-dan-Casting.md) | [E01 · Rp 18,5 Juta yang Hilang](04-Struk-Terakhir/E01/Naskah-E01.md) | **Selesai** ([MP4](04-Struk-Terakhir/E01/Output/F04-E01-Struk-Terakhir.mp4)) |
| **#3** | **05 · Kos No. 7** (`05-Kos-No-7/`) | **Horor-Komedi Urban / Rules-Horror Anak Kos** (uji share malam hari & rewatch >100% cari petunjuk hantu) | Bagas (20M) & Bu Dar (54F) · [Casting](05-Kos-No-7/Cerita-dan-Casting.md) | [E01 · Aturan No. 1: Kulkas Jam Dua](05-Kos-No-7/E01/Naskah-E01.md) | **Selesai** ([MP4](05-Kos-No-7/E01/Output/F05-E01-Kos-No-7.mp4)) |

## Proyek 01 · Dua Puluh Liter

**Storyboard dan Gemini** — [Mulai di sini](01-Dua-Puluh-Liter/Storyboard/MULAI.md) · [Studio offline](01-Dua-Puluh-Liter/Storyboard/Studio-Gemini.html) · [42 panel PDF](01-Dua-Puluh-Liter/Storyboard/Storyboard-Dua-Puluh-Liter.pdf) · [Prompt utama](01-Dua-Puluh-Liter/Storyboard/Gemini/Prompt-Gemini.md). Cek catatan kontinuitas sebelum merender. Saat instruksi visual berbeda, peran kamera mengacu pada Gambar.md bersama koreksi di MULAI.md.

> “Bu, aku laku berapa liter?”

Di Pulau Lamat, satu jeriken air bisa dibayar dengan melupakan orang yang paling disayang. Bus terakhir ke kota berangkat jam lima. Ada dua orang dan satu karcis.

**Kalau ingin menikmati ceritanya tanpa bocoran**, baca [Harga](01-Dua-Puluh-Liter/01-Harga/Naskah.md), [Struk](01-Dua-Puluh-Liter/02-Struk/Naskah.md), lalu [Sebangku](01-Dua-Puluh-Liter/03-Sebangku/Naskah.md). Baca hanya adegan bertanda waktu dahulu. Sinopsis kerja di setiap awal file mengandung petunjuk.

**Kalau ingin memproduksi**, mulai dari [cerpen dan aturan dunia](01-Dua-Puluh-Liter/Cerita.md), [pedoman visual dan suara](01-Dua-Puluh-Liter/Produksi.md), serta [riset, tes dan rilis](01-Dua-Puluh-Liter/Riset-dan-Rilis.md) sesuai kebutuhan. [Acuan loket](01-Dua-Puluh-Liter/Visual/Loket.png) dan [acuan bus](01-Dua-Puluh-Liter/Visual/Sebangku.png) ada dalam folder Visual.

| Urutan | Cerita | Gambar, hook dan caption | Rekaman | Subtitel |
|---|---|---|---|---|
| 01 · 51 dtk | [Harga](01-Dua-Puluh-Liter/01-Harga/Naskah.md) | [9 nomor shot](01-Dua-Puluh-Liter/01-Harga/Gambar.md) | [15 cue](01-Dua-Puluh-Liter/01-Harga/Dubbing.md) | [ID.srt](01-Dua-Puluh-Liter/01-Harga/ID.srt) |
| 02 · 55 dtk | [Struk](01-Dua-Puluh-Liter/02-Struk/Naskah.md) | [9 nomor shot](01-Dua-Puluh-Liter/02-Struk/Gambar.md) | [17 cue](01-Dua-Puluh-Liter/02-Struk/Dubbing.md) | [ID.srt](01-Dua-Puluh-Liter/02-Struk/ID.srt) |
| 03 · 68 dtk | [Sebangku](01-Dua-Puluh-Liter/03-Sebangku/Naskah.md) | [11 nomor shot](01-Dua-Puluh-Liter/03-Sebangku/Gambar.md) | [21 cue](01-Dua-Puluh-Liter/03-Sebangku/Dubbing.md) | [ID.srt](01-Dua-Puluh-Liter/03-Sebangku/ID.srt) |

**Tahap sekarang** — Praproduksi tiga episode selesai ditulis. Audio masih berupa naskah dan petunjuk dubbing, atas pilihan Gung. Gambar adalah referensi pemeran dan latar. Belum ada rekaman dubbing, video bergerak, hasil uji penonton, atau unggahan. Jangan menganggap durasi sementara sebagai hasil pengukuran video.

## Proyek 01R · Empat Menit (Versi Romantis · Animasi 3D + Audio Final)

**Cerita, Aturan RAM, Riset Audio & Animasi 3D** — [Cerita & Kontinuitas](01R-Empat-Menit/Cerita.md) · [Aturan Anti-Leak & Hemat RAM](01R-Empat-Menit/RULES-ANIMASI-3D.md) · [Riset Audio TikTok](01R-Empat-Menit/Audio/Riset-Audio-TikTok.md) · [Audit Render](01R-Empat-Menit/Animasi-3D/Output/render-audit.json) · [Trilogi Penuh 3D + Audio (176 dtk)](01R-Empat-Menit/Animasi-3D/Output/01R-Empat-Menit-Trilogi-3D.mp4). Referensi visual 3D berada di `01R-Empat-Menit/Visual/` dan seluruh stem audio (dubbing Indonesia, SFX, musik, mix `-15 LUFS`) berada di `01R-Empat-Menit/Audio/`.

| Urutan | Cerita | Rekaman | Subtitel | Animasi 3D Final (720×1280 · 24 fps · AAC 48 kHz) |
|---|---|---|---|---|
| E01 · 54 dtk | [Rekor](01R-Empat-Menit/E01/Naskah.md) | [Dubbing](01R-Empat-Menit/E01/Dubbing.md) | [ID.srt](01R-Empat-Menit/E01/ID.srt) | [E01-Rekor-3D.mp4](01R-Empat-Menit/Animasi-3D/Output/E01-Rekor-3D.mp4) |
| E02 · 56 dtk | [Pulpen](01R-Empat-Menit/E02/Naskah.md) | [Dubbing](01R-Empat-Menit/E02/Dubbing.md) | [ID.srt](01R-Empat-Menit/E02/ID.srt) | [E02-Pulpen-3D.mp4](01R-Empat-Menit/Animasi-3D/Output/E02-Pulpen-3D.mp4) |
| E03 · 66 dtk | [Yang Mulai Duluan](01R-Empat-Menit/E03/Naskah.md) | [Dubbing](01R-Empat-Menit/E03/Dubbing.md) | [ID.srt](01R-Empat-Menit/E03/ID.srt) | [E03-Yang-Mulai-Duluan-3D.mp4](01R-Empat-Menit/Animasi-3D/Output/E03-Yang-Mulai-Duluan-3D.mp4) |

### E01-TikTok-V2 · Rekor 4 Menit (Soft-Block Vinyl Toon 3D · 42,4 dtk · 30 fps)
- **Video Final Lengkap Audio & FX:** [E01-Rekor-4-Menit-TikTok-V2.mp4](01R-Empat-Menit/E01-TikTok-V2/Output/E01-Rekor-4-Menit-TikTok-V2.mp4)
- **Naskah Cepat TikTok:** [Naskah-TikTok.md](01R-Empat-Menit/E01-TikTok-V2/Naskah-TikTok.md) · **Contact Sheet 12 Beat:** [Contact-E01-TikTok-V2.jpg](01R-Empat-Menit/E01-TikTok-V2/Output/Preview-Keyframes/Contact-E01-TikTok-V2.jpg) · **Audit RAM & Render:** [audit_v2.json](01R-Empat-Menit/E01-TikTok-V2/Output/audit_v2.json)
- **Skill & Setup Tim Agen:** [SKILL.md](Skills/tiktok-block3d-shorts/SKILL.md) · [Reverse Engineering TikTok](Skills/tiktok-block3d-shorts/references/REVERSE-ENGINEERING-TIKTOK.md) · [Setup Tim Agen](Skills/tiktok-block3d-shorts/agents/TEAM-SETUP.md) · [Peran Animator 3D](Peran/Animator3D.md)

### Deep Research Library (Fondasi Menuju Production-Ready)
Seluruh riset ilmiah, teori film vertikal, persona audiens, gaya karakter 3D non-kotak, dan suara Indonesia tersimpan di [00-MASTER-RESEARCH-SYNTHESIS.md](Studio/Riset/Deep-Research/00-MASTER-RESEARCH-SYNTHESIS.md):
1. [01 · Sinematografi & Tata Bahasa Kamera Vertikal 9:16](Studio/Riset/Deep-Research/01-Vertical-Cinematography-and-Camera-Grammar.md)
2. [02 · Pencahayaan, Color Script & Dunia 3D Hidup](Studio/Riset/Deep-Research/02-Lighting-Color-Atmosphere-and-Living-Worlds.md)
3. [03 · Psikologi Adiksi Film Vertikal & Kurva Double-Hook](Studio/Riset/Deep-Research/03-Vertical-Film-Psychology-and-Narrative-Arc.md)
4. [04 · Channel Viral Konsisten & Desain Karakter 3D Otentik](Studio/Riset/Deep-Research/04-Viral-AI-3D-Channels-and-Authentic-Character-Design.md)
5. [05 · Suara Cewek/Cowok Indonesia Open-Source & Voice Conversion](Studio/Riset/Deep-Research/05-Indonesian-Voice-OpenSource-and-Expressive-Acting.md)
6. [06 · Persona Penonton Indonesia & Standar Naskah `director-md/1.0`](Studio/Riset/Deep-Research/06-Target-Audience-Personas-and-Copywriting-System.md)

## Proyek 02 · Bekal Kedua (Drama Keseharian)

Naskah, dubbing, subtitel, dan sketsa 3 episode tersedia di `02-Bekal-Kedua/` (`E01`, `E02`, `E03`, `Sketsa/`), bersama demo insert 3D C++ di `../work/animasi/Dua-Bekal.mp4`.

## Pilih peran sesuai pekerjaan

Setiap panduan dapat dijalankan oleh AI yang sama atau diberikan ke subagen bila diminta. Untuk satu perbaikan lokal, gunakan satu peran. Buka peran tambahan hanya bila ada bagian yang benar-benar bergantung padanya.

| Jika permintaannya… | Pemilik pekerjaan | Hasil yang harus terlihat |
|---|---|---|
| Tentukan dunia, lengkung musim, atau ubah twist | [Showrunner](Peran/Showrunner.md) | Rangka sebab akibat, harga pilihan, dan dampak ke episode lain |
| Tulis adegan atau perhalus ucapan | [Penulis skenario](Peran/Penulis.md) | Aksi dan dialog yang enak diucapkan |
| Bikin caption, sampul, judul atau komentar | [Copywriter](Peran/Copywriter.md) | Teks pendek siap pakai yang tidak membocorkan jawaban |
| Cek riset penonton dan pembuka | [Produser hook](Peran/Hook.md) | Dua pembuka yang bisa dibandingkan, cara mengukur dan keputusan |
| Arahkan pemain dan tempo adegan | [Sutradara](Peran/Sutradara.md) | Tujuan, blocking dan perubahan emosi yang tampak |
| Pilih sudut, cahaya, lensa dan gerak | [Penata kamera](Peran/Kamera.md) | Shot dengan posisi, cahaya, bukti dan sambungan |
| Siapkan pembuatan film AI | [Filmmaker dan produser AI](Peran/Filmmaker.md) | Referensi, prompt, urutan pembuatan dan pilihan hemat |
| Tentukan intonasi atau rancangan audio | [Pengarah dubbing dan suara](Peran/Suara.md) | Cue, dua arahan take, efek dan uji dengar |
| Susun edit, cek logika atau finalisasi | [Editor dan penjaga kontinuitas](Peran/Editor.md) | Daftar perbaikan per waktu dan berkas sinkron |

## Aturan bersama

1. Untuk fakta dunia rujuk Cerita.md. Untuk kata yang diucapkan dan siapa yang bicara rujuk Naskah.md. Untuk jam masuk setiap dialog rujuk Dubbing.md. Untuk kamera rujuk Gambar.md. Untuk ekspor teks rujuk ID.srt. Jika inkonsisten, periksa keputusan terbaru dan perbaiki salinan turunannya.
2. Pisahkan usulan dari versi yang berlaku. Permintaan kritik cukup dijawab dengan kritik. Jika diminta menyunting, ubah bagian terkait dan telusuri dampak ke dokumen lain. Bila bekerja bersama, satu penanggung jawab menyatukan perubahan per berkas.
3. Tulis tindakan yang bisa terlihat atau terdengar. Jangan merusak percakapan untuk menjelaskan dunia. Setiap twist butuh petunjuk yang sudah tertangkap sebelumnya. Setiap episode harus menuntaskan setidaknya satu pertanyaan.
4. Jika dialog berubah, cocokkan naskah, tabel dubbing, dan SRT. Jika waktu berubah, cek semua nomor shot, durasi di tabel ini dan kemunculan bukti. Jika membuat materi promosi, pastikan twist tidak muncul di cover, caption atau thumbnail.
5. Hormati tahap yang sedang diminta. Gunakan tokoh dan suara fiktif orisinal. Jangan membuat profil suara, mengunggah, atau membelanjakan kredit layanan tanpa arahan yang sesuai. Saat menyerahkan hasil, bedakan rancangan, aset yang sudah dihasilkan, dan hasil yang telah diuji.
6. Untuk proyek baru, buat folder bernomor di samping proyek 01, gunakan susunan yang serupa sesuai kebutuhan, lalu tambahkan ke indeks ini. Jangan memindahkan aturan Pulau Lamat ke cerita lain.
7. **Kewajiban Vault Anti-Hilang Data (`Studio/Alat/studio_vault.py`):** Semua agen (Codex/GPT, Claude CLI, Antigravity) **WAJIB** menjalankan `python3 Studio/Alat/studio_vault.py snapshot --push` setiap selesai merender video/audio atau mengubah skrip engine/naskah, dan **dilarang keras** menghapus atau mengubah isi `Studio/Vault/Immutable-Archive/`.

## Contoh permintaan berikutnya

- “Uji tiga detik awal Harga dengan gambar berbeda. Pertahankan audionya.” Pilih produser hook. Buka kamera jika komposisi perlu diubah.
- “Bikin dialog struk lebih lucu tanpa menambah durasi.” Pilih penulis. Sinkronkan tiga berkas episode 02 bila revisi diterapkan.
- “Siapkan syuting percobaan adegan Lastri memanggil Mbak.” Pilih sutradara dan penata kamera untuk rencana. Pilih filmmaker hanya bila perlu membuat aset.
- “Periksa apakah penonton bisa menebak akhir secara adil.” Pilih editor, baca tiga naskah tanpa cerpen dahulu, lalu bandingkan dengan aturan dunia.
