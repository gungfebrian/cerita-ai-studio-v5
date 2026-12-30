# Aturan Produksi & Efisiensi Animasi 3D — 01R · Empat Menit

Dokumen ini mengunci aturan ketat untuk mencegah **kebocoran memori (memory leak)**, **kebocoran data (data leak)**, dan **komputasi berulang yang sia-sia**, demi menjaga kestabilan dan **umur pakai (lifespan) RAM terpadu 24 GB & SSD Mac Apple Silicon**.

---

## 1. Aturan Anti-Kebocoran Memori (RAM Lifespan & Zero Leak)

1. **Alokasi Tetap Sekali di Awal (Static Pre-Allocation)**
   - Alokasikan tepat **satu** `MTLTexture` warna (`bgra8Unorm`, `.storageModeShared`), **satu** `MTLTexture` kedalaman (`depth32Float`, `.storageModePrivate`), dan **satu** buffer piksel CPU (`W × H × 4` byte ≈ 3,68 MiB untuk 720×1280) di luar loop frame.
   - Dilarang mengalokasikan tekstur, mesh, atau array piksel baru secara tak terbatas di dalam loop per frame.
2. **Isolasi `autoreleasepool` Per Frame**
   - Setiap iterasi render satu frame wajib dibungkus `autoreleasepool { ... }` agar objek sementara Objective-C / Metal / SceneKit langsung dibebaskan sebelum frame berikutnya berjalan.
3. **Satu Pekerjaan Render Berat pada Satu Waktu (Serialized Heavy Compute)**
   - Dilarang menjalankan lebih dari satu proses render 3D berat secara bersamaan pada Mac 24 GB.
   - Paralelisme subagen hanya dipakai untuk tugas ringan & independen (penulisan modul terpisah, pembuatan aset visual berbasis cloud, riset, dan QC), **bukan** untuk menumpuk banyak proses render lokal sekaligus.
4. **Pengawasan Ketat via `render_guard.py`**
   - Setiap render wajib dijalankan melalui `work/guard/render_guard.py` dengan batas awal ketat:
     - `--rss-mib 2048` (maksimum 2 GiB RSS grup — < 9% total RAM 24 GB, jauh di bawah ambang swap)
     - `--min-free-gib 15` (cadangan ruang SSD minimum 15 GiB)
     - `--timeout 300` (batas waktu keras per episode)
     - `--interval 0.5` dan `--grace 2` (SIGTERM lalu SIGKILL otomatis pada seluruh process group jika melampaui batas — nol proses yatim/orphan).
5. **Audit Kurva RSS Datar (Flat RSS Audit)**
   - Renderer mencetak `rss_mib` berkala (tiap 48 frame + frame terakhir).
   - Kriteria lulus: selisih RSS setelah pemanasan (frame 48 ke frame akhir) harus stabil/datar tanpa tren naik terus-menerus, dan `wait4_peak_mib` harus tetap di bawah batas.

---

## 2. Aturan Nol Komputasi Berulang (Zero Wasted Computation)

1. **Kompilasi Sekali, Pakai Berulang (Build Once)**
   - Mesin render Swift+Metal dikompilasi **satu kali** ke biner ARM64 optimal (`-O`) dengan cache berbasis hash SHA-256 sumber kode. Jika sumber tidak berubah, kompilasi dilewati otomatis.
2. **Baking Aset & Tekstur Sekali di Startup**
   - Geometri wajah (`canonical_face_model.obj`), seluruh tekstur PBR prosedural, peta lingkungan HDR (IBL), dan tekstur prop statis dibentuk **satu kali** saat startup dan direferensikan ulang antar-adegan.
   - Tekstur dinamis (angka stopwatch, gelombang suara ponsel, subtitel) hanya diperbarui saat nilainya benar-benar berubah (dirty-flag cache).
3. **Streaming Pipa Langsung + Hardware VideoToolbox (Zero Intermediate Frame Dump)**
   - Frame mentah dialirkan langsung lewat UNIX pipe (`stdout -> ffmpeg stdin`) memakai akselerasi Media Engine perangkat keras Apple Silicon (**`-c:v h264_videotoolbox -profile:v high -q:v 72 -allow_sw 0`**) — menekan RAM `ffmpeg` dari ~790 MiB menjadi ~100–150 MiB serta menjaga CPU tetap dingin.
   - Dilarang menulis ribuan file PNG/EXR sementara ke SSD untuk render produksi, dan setiap dialog TTS (`VoxCPM2-4bit`) wajib di-cache per kalimat berbasis SHA-256 (`clips_v4/cache_v4.json`).
4. **Validasi Keyframe Cepat Sebelum Render Penuh**
   - Sebelum merender 4.000+ frame penuh, render **18 keyframe representatif** (1 per adegan) terlebih dahulu lalu inspeksi visual (framing, prop, pencahayaan, kontinuitas). Hanya setelah lulus QC baru jalankan render video penuh.
5. **Cache Manifest Berbasis SHA-256**
   - Setiap episode menyimpan sidik jari masukan (kode engine + aset visual + file `.srt`) di `Animasi-3D/manifest.json`. Menjalankan ulang pipeline otomatis melewati episode yang sudah terverifikasi identik (nol render ulang sia-sia).

---

## 3. Aturan Anti-Kebocoran Data (Zero Data Leak)

1. **Pemrosesan 100% Lokal & Privat untuk Render**
   - Mesin render dan encoder tidak membuka koneksi jaringan, tidak mengirim telemetri, dan tidak mengunggah aset mentah atau file proyek ke layanan eksternal.
2. **Kebersihan Metadata & Path**
   - Output MP4 membersihkan metadata yang tidak perlu (`-map_metadata -1`) agar jalur direktori lokal, nama host, atau informasi sistem pribadi tidak bocor ke file video final.
3. **Kebersihan File Sementara**
   - Seluruh berkas sementara berada dalam `TemporaryDirectory` atau direktori terkelola yang dibersihkan otomatis saat selesai, tanpa meninggalkan sampah di `/tmp`, Desktop, atau folder sistem.
4. **Isolasi Aset Sumber Asli**
   - Seluruh berkas asli buatan Astra (`01-Dua-Puluh-Liter`, `02-Bekal-Kedua`, `01R-Empat-Menit/E01..E03`) tidak pernah ditimpa; keluaran 3D masuk ke subdirektori khusus `01R-Empat-Menit/Animasi-3D/` dan `01R-Empat-Menit/Visual/`.

---

## 4. Ringkasan Ambang Operasional Mac 24 GB (Apple M5)

| Parameter | Batas Ketat | Tujuan |
|---|---:|---|
| Pekerjaan render aktif serentak | `1` proses | Mencegah rebutan Unified Memory & swap SSD |
| Batas RSS grup (`render_guard.py`) | `2048 MiB` | Menjaga Memory Pressure tetap hijau |
| Cadangan disk kosong minimum | `15 GiB` | Mencegah kegagalan tulis & degradasi SSD |
| Format output produksi | `720×1280` · 9:16 · 24 fps · Rec.709 | Optimal untuk TikTok/Reels & hemat komputasi |
| Audio | Tanpa audio (`-an`) | Sesuai aturan proyek (belum ada dubbing final) |
| Kebocoran file sementara | `0` berkas tersisa | Menjaga kebersihan workspace & privasi |
