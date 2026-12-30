# MASTER PROMPT ANTREAN TIDUR BERURUTAN (SEQUENTIAL OVERNIGHT BATCH PIPELINE — CLAUDE CODE)

**Mode Eksekusi:** **100% OTONOM TANPA BERHENTI BERTANYA** (User sedang tidur!)  
**Aturan Konkurensi:** **STRICT SEQUENTIAL QUEUE (`1-by-1`)** — **DILARANG KERAS** menjalankan 2 proses `Blender` atau `VoxCPM2` secara paralel! Selesaikan `JOB 1 -> QC & Cleanup -> sleep 15 -> JOB 2 -> QC & Cleanup -> sleep 15 -> JOB 3 -> Tulis Laporan Akhir`.  
**BATASAN TEGAS:** **HANYA kerjakan `SB01 Part-01 (V1.1)`, `SB01 Part-02`, dan `SB01 Part-03`!** JANGAN merender atau menyentuh `Aura-Video/Episode-03-Logika-Game` (masih menunggu approval cerita dari user).

---

## DAFTAR DOKUMEN WAJIB BACA DI AWAL
1. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/DIRECTOR-OVERNIGHT-AUDIT.md`
2. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/RULES-VISUAL-3D-SINEMA.md`
3. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/RULES-SUARA-VOXCPM2.md`
4. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/CHOREOGRAPHY-BIBLE-SB01.md`

---

## ATURAN GLOBAL ANTI-REGRESI (WAJIB DI KE-3 VIDEO!)
1. **ZERO DOUBLE-LIP BUG (ANTI-2-BIBIR BERTUMPUK):**
   - Mesh kepala KayKit (`Protagonist_A/B`) sudah punya pahatan bibir asli.
   - Jika seorang karakter **0% berbicara lewat mulut di suatu episode** (contoh: `Damar` di `SB01 Part-01`), **JANGAN pasang `attach_lipsync_mouth`** (`c.ctrl = None`, `c.m_parts = []`).
   - Untuk karakter yang berbicara lewat mulut: saat `v <= 0.025`, set **`o.hide_render = True`** pada **SELURUH** objek anak mulut tempelan (`LipRim`, `Cavity`, `Tongue`, `Teeth`) dan **bake `hide_render` per frame** di `Bake` agar saat diam wajah kembali 100% bersih ke bibir pahatan asli!
   - Saat `v > 0.025`, warnai `LipRim` mengikuti warna kulit gelap natural (`skin_color * 0.64`, `roughness = 0.82`, `specular = 0.18` — **DILARANG** putih/pink pucat plastik!) dan batasi bukaan maksimum `min(v, 0.72) * 0.82`.
2. **SAFE MALE VOICE PITCH (`-18Hz` s/d `+6Hz`):**
   - **DILARANG KERAS** memakai `pitch > +12Hz` (seperti `+70Hz`) pada karakter pria mana pun!
   - Semua take suara wajib lolos **Whisper Auto-QC `coverage >= 0.85`** (target `>= 0.90`) dan `0%` tanda `...` / `0%` kata `ALL-CAPS` pada `tts_text`.
3. **POST-ENCODE MP4 AUDIO GATE & HEMAT RUANG SSD (`80 GiB` Tersisa):**
   - Semua render multi-shot wajib lewat `Studio/Alat/render_multishot.py` (dibungkus `render_guard.py --rss-mib 2560 --min-free-gib 25`).
   - Setiap MP4 final wajib lolos **`True Peak <= -1.5 dBTP`** di sekitar `-15 LUFS` (`alimiter=limit=0.835` + `aac_at 320k`).
   - Setelah MP4 `_HD.mp4` final dan `Output/QC/contact_sheet_*.png` terverifikasi untuk sebuah Job, **hapus file sementara `Output/*_visual.mp4` (file bisu perantara)** dan pastikan tidak ada folder `_tmp_*_frames` tersisa agar SSD tetap hemat, lalu `sleep 15` sebelum mulai Job berikutnya.

---

## URUTAN 3 PEKERJAAN BERANTAI (KERJAKAN SATU PER SATU SAMPAI TUNTAS!)

### JOB 1 · REVISI BEDAH `SB01 Part-01` (`V1.1`)
- **Folder:** `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-01`
- **Sumber Naskah Terbaru:** `../Naskah-P01.md` (baris `L02`, `L06`, `L12`, `L14` sudah diperbarui!).
- **Langkah Wajib:**
  1. Jalankan ulang `Audio/parse_naskah.py`. Di `Audio/voices_p01.py`, ubah `bagas` dari `pitch="+70Hz"` menjadi `rate="+12%"`, `pitch="+4Hz"`. Generate & score ulang baris `L02,L06,L12,L14` (pastikan F0 Bagas di rentang pria normal `105–155 Hz` dan kata `"Si si tivi depan"` jernih).
  2. Di `Audio/mix_p01.py`, ganti `kode=wt("L06", "kode")-.08` menjadi `kode=wt("L06", "terdaftar")-.08`, lalu jalankan `mix_p01.py`.
  3. Terapkan **Zero Double-Lip Bug** di `Blender/sb01_core.py` & `Blender/sb01_set.py` (`damar()` `mouth=False`; `aris()` & `bagas()` bake `hide_render` saat `v <= 0.025` + warna bibir natural kulit), hapus manipulasi `A.ctrl` & `D.ctrl` di `shots/render_sh02.py`, perbarui label `make_textures.py` (`"pemilik penarikan: ARIS WIJAYA"`), dan haluskan garis hujan `sb01_set.py` (`w = 0.0012`, `em = 0.22`).
  4. Render multi-shot -> mux subtitel ke `Output/SB01_P01_TandaTanganHariJumat_HD.mp4` -> buat `Output/QC/contact_sheet_p01_v11_12kf.png` -> verifikasi `True Peak <= -1.5 dBTP` -> hapus `Output/SB01_P01_visual.mp4` -> `sleep 15`.

---

### JOB 2 · PRODUKSI PENUH `SB01 Part-02` (*"Sarapan dari Pengkhianat"*)
- **Folder Target:** `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-02`
- **Sumber Naskah & Kontrak:**
  - `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Naskah-P02.md`
  - `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/P02_shots_and_beats_contract.json`
- **Poin Sutradara Wajib:**
  - Reuse engine `Part-01/Blender/sb01_core.py` yang sudah bebas bug 2 bibir (kali ini `damar` berbicara di `L04` & `L08`, jadi aktifkan mulut `hide_render`-baked untuk `damar`, `bagas`, dan tokoh baru `hendra` — kepala montir 52 tahun ber-*wearpack* biru pudar & rambut pelipis uban, anchor suara pria tua serak rendah `pitch="-10Hz"`).
  - **`Shot 01` WAJIB menampilkan *Flashback Match-Cut Hari Pemakaman* (`00:00–00:02.8` -> `00:02.8–00:08.5`):** `2,8 detik` pertama di makam hujan kelabu (`SET E-Mini`: nisan kayu `ALM. WIRYO`, Damar berbaju hitam tertunduk, tangan kanan Bagas berbaju hitam menepuk bahu kiri Damar sambil menangis) -> **MATCH-CUT posisi bahu & tangan 1:1** ke ruang makan terang pagi (`SET C1`: Bagas kaos polo biru menepuk bahu Damar sambil menaruh mangkuk bubur, lalu kamera *truck* turun ke bawah meja memperlihatkan layar HP Bagas yang sedang membuka chat `Ayah`)!
  - Di `Shot 04–05` (`SET C2` Kantor Notaris), pastikan **Map Biru** & **Map Merah Bata** terlihat tajam di `Y < 1160 px`.
  - Output Final: `Part-02/Output/SB01_P02_SarapanDariPengkhianat_HD.mp4` + `Part-02/Output/QC/contact_sheet_p02_12kf.png` (`True Peak <= -1.5 dBTP`, hapus `*_visual.mp4`, `sleep 15`).

---

### JOB 3 · PRODUKSI PENUH `SB01 Part-03` (*"Saksi Jam Sebelas Malam — Cameo Bang Asep"*)
- **Folder Target:** `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Part-03`
- **Sumber Naskah & Kontrak:**
  - `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/Naskah-P03.md`
  - `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Serial-Section-B/01-Tanda-Tangan-Hari-Jumat/P03_shots_and_beats_contract.json`
- **Poin Sutradara Wajib:**
  - **Babak 1 (`Sh01–Sh03` · `SET B` Pos Kopi Belakang Pagar 05.15 WIB):** Link/import karakter resmi **Bang Asep** (`Studio/Master-Rigs/Master_Asep.blend` + `EsKopi.glb` + Sandal Swallow 3D di `Y < 1160 px` + HP bekas terpasang di tiang kayu menghadap jalur belakang garasi untuk menjaga tabung gas & galon warung). Gunakan anchor suara asli Bang Asep (`Aura-Video/Episode-02/Audio/` atau `Aura-Video/Assets/Audio-V4/anchors/studio_asep.wav`). Di `Sh02`, kelopak mata kiri Asep melek `(1.0, 0.0)` sementara kanan tetap merem!
  - **Babak 2 (`Sh04–Sh06` · Reuse `SET A` Kantor Garasi Malam Hujan):** Printer meja mengeluarkan tepat **3 lembar kertas** lalu LED indikator kertas berkedip habis; Om Aris menolak membaca halaman ke-4 dan menandatangani akta di atas materai.
  - **Babak 3 (`Sh07–Sh09` · `SET A` Sabtu Pagi Terang):** Kurir bank/penagih menyerahkan amplop merah penyitaan langsung ke tangan Om Aris (rekening uang curiannya beku, sementara tagihan kredit Rp 1,4 M jatuh tempo menyita rumah pribadi Aris Wijaya!).
  - Output Final: `Part-03/Output/SB01_P03_SaksiJamSebelasMalam_HD.mp4` + `Part-03/Output/QC/contact_sheet_p03_12kf.png` (`True Peak <= -1.5 dBTP`, hapus `*_visual.mp4`).

---

## LAPORAN BANGUN TIDUR WAJIB
Setelah ke-3 Job (`SB01 Part-01 V1.1`, `Part-02`, dan `Part-03`) selesai, tulis laporan ringkas lengkap (durasi, ukuran file, nilai LUFS & dBTP masing-masing MP4, skor Whisper rata-rata, dan sisa ruang SSD Mac) ke:
`/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/OVERNIGHT-RUN-REPORT.md`
