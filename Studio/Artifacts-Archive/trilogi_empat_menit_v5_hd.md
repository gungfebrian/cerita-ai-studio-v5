# Trilogi Full-HD `1080×1920` — `01R · Empat Menit` (V5 · E01–E03)

> [!IMPORTANT]
> Seluruh kritik dari 3 screenshot HP V4 telah diselesaikan dan diverifikasi lewat *contact sheet* + inspeksi video-audio akhir pada **Full-HD `1080×1920` · 30 fps · 4× Metal MSAA · `4096×4096` soft shadows · Hardware Metal SSAO** tanpa mengorbankan kualitas render.

## Ringkasan Perbaikan Utama (V4 → V5)

| Area Review | Masalah di V4 | Solusi Terverifikasi di V5 |
|---|---|---|
| **Properti Melayang** | Pulpen biru & stopwatch sempat melayang beberapa cm dari tangan Sari | **100% Parent-Linked (`addChildNode`)** ke `rightHandPropSocket` / `leftHandPropSocket` & `chestPocketSocket`. Khusus momen pulpen jatuh di E01, dilepas dari koordinat dunia aktual telapak tangan Sari (`convertPosition`). |
| **Exposure & Oversaturation** | Wajah terlalu terang / pucat kapur & kilap rambut plastik | Kulit *matte clay-vinyl* hangat natural, rambut *matte* tanpa *specular* plastik (`clearCoat = 0`), *3-point studio lighting* terkalibrasi (nol *whiteout*, nol *oversaturated*), dan kaki duduk berengsel (`hip → knee → shoe`). |
| **Isi Air & Lokasi / Vibe** | Kotak kuning datar & latar kurang jelas | **Depot Air Isi Ulang Galon 19L** khas Indonesia (galon biru bergaris ala Aqua terisi air & gelembung di bilik *stainless* UV + laut/kelapa pesisir), **Halte Bus Kayu Pesisir (`BUS TERAKHIR 17.00`)** + bus masuk di E02, serta **Interior Bus Pesisir Senja** di E03. |
| **Alur & Bridging Cerita** | Perpindahan ke voice note putus terlalu mendadak, fungsi pulpen & alasan putus belum terjembatani | **Trilogi utuh 3 episode (`E01`–`E03`)**: E01 menjelaskan modus pinjam pulpen & jembatan *"di HP saya ada rekaman suara..."*; E02 mengungkap **`TRANSAKSI 12/12 · HAPUS PERMANEN`** + kilas balik Bima + sketsa pulpen di buku saku; E03 penutup *full-circle* sebangku di bus senja + stopwatch **`00:01 → 00:03`**. |

## Preview QC Contact Sheet (`E01` · `E02` · `E03`)

````carousel
![Contact Sheet E01 — Rekor Empat Menit (Full-HD 4x MSAA)](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/contact_sheet_trilogi_v5_e01.png)
<!-- slide -->
![Contact Sheet E02 — Struk Kedua Belas (Full-HD 4x MSAA)](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/contact_sheet_trilogi_v5_e02.png)
<!-- slide -->
![Contact Sheet E03 — Yang Mulai Duluan (Full-HD 4x MSAA)](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/contact_sheet_trilogi_v5_e03.png)
````

## Berkas Final Siap Kirim (`[REDACTED-PHONE]`)

Semua file final sudah disalin ke folder pengiriman [Kirim-Ke-HP-Uji-Pasar](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Kirim-Ke-HP-Uji-Pasar):

| Episode | Judul | Resolusi / Codec | Durasi | Ukuran | Lokasi File |
|---|---|---|---|---|---|
| **E01** | *Rekor Empat Menit* | `1080×1920` · 30fps · 4× MSAA · High H.264 + AAC 48kHz | `54.61s` | `46 MiB` | [01a_Empat-Menit-E01-HD.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Kirim-Ke-HP-Uji-Pasar/01a_Empat-Menit-E01-HD.mp4) |
| **E02** | *Struk Kedua Belas* | `1080×1920` · 30fps · 4× MSAA · High H.264 + AAC 48kHz | `35.13s` | `30 MiB` | [01b_Empat-Menit-E02-HD.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Kirim-Ke-HP-Uji-Pasar/01b_Empat-Menit-E02-HD.mp4) |
| **E03** | *Yang Mulai Duluan (Final)* | `1080×1920` · 30fps · 4× MSAA · High H.264 + AAC 48kHz | `25.10s` | `24 MiB` | [01c_Empat-Menit-E03-HD.mp4](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Kirim-Ke-HP-Uji-Pasar/01c_Empat-Menit-E03-HD.mp4) |

> [!TIP]
> **Keamanan Hardware:** Render Full-HD dijalankan seri 1 episode per waktu di bawah `render_guard.py` — puncak RAM seluruh pipa hanya **`190 MiB`**, nol proses yatim (*orphan*), dan ruang kosong SSD terjaga di **`79.0 GiB`** (>15–20% margin aman).
