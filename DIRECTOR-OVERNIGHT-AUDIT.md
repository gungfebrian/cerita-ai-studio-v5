# LAPORAN AUDIT SUTRADARA (OVERNIGHT BATCH QUEUE)
**Tanggal Audit:** 30 Desember 2026  
**Auditor / Sutradara:** Antigravity  
**Target Eksekusi Tidur (Sequential 1-by-1 di Claude CLI — HANYA 3 VIDEO SERIAL SB01):**
1. **`SB01 Part 1 (V1.1 Patch)`** — *Jangan Hentikan Orang Serakah* (~18–22 menit)
2. **`SB01 Part 2 (Full Build)`** — *Sarapan dari Pengkhianat + Flashback Match-Cut Pemakaman* (~55–65 menit)
3. **`SB01 Part 3 (Full Build)`** — *Saksi Jam Sebelas Malam (Cameo Bang Asep)* (~55–65 menit)

*(Catatan: `ASEP Ep 3: Logika Game RPG` di-HOLD dulu dari antrean render malam ini — menunggu audit & approval cerita langsung dari user).*

---

## 1. Matriks Kelulusan 5 Persona Penonton TikTok + Cascading Dopamine Loop

| Video | P1: Cold FYP Jam 1 Malam | P2: Awam Anti-Jargon | P3: Detektif Komentar +62 | P4: Dopamine Loop (Tiap 15–20s) | P5: Emosi / Humor Shareable | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`SB01 Part 1 (V1.1)`** | **PASS** (Flash-forward akta belum 40 hari wafat) | **PASS** (Kredit solar ke rekening penampung Om Aris) | **PASS** (Faktur pajak tersimpan di server online) | **PASS** (4 Head Fakes dalam 84 dtk) | **PASS** (Sepupu paling dipercaya ternyata komplotan) | **SIAP PATCH** |
| **`SB01 Part 2`** | **PASS** (Dibuka *Match-Cut* tepukan bahu pemakaman -> bubur pagi) | **PASS** (Utang CV otomatis menempel ke rumah & mobil pribadi) | **PASS** (Cek CCTV *"semalam"*; `"saya"` vs `"ayahmu"` jelas) | **PASS** (4 Head Fakes dalam 72 dtk) | **PASS** (Bubur hangat di atas meja vs chat tusukan di bawah meja) | **SIAP RENDER** |
| **`SB01 Part 3`** | **PASS** (Sebut jelas *"malam kematian kakaknya"* di `L01`) | **PASS** (*"Kertas habis di halaman tiga, aturan utang di halaman empat"*) | **PASS** (HP bekas di tiang warung Asep buat jagain tabung gas & galon; skakmat 2 arah rekening beku + kredit jatuh tempo) | **PASS** (4 Head Fakes dalam 76 dtk + Cameo Asep) | **PASS** (Kepuasan dingin Sabtu pagi Om Aris kena tagih rumahnya sendiri) | **SIAP RENDER** |
| **`ASEP Ep 3: Logika Game RPG`** | Draft siap | Draft siap | Draft siap | Draft siap | Draft siap | **HOLD (Menunggu Approval User)** |

---

## 2. Hard Gate Teknis Wajib Dipatuhi Claude Sepanjang Malam (Zero-Regression)

1. **Sequential Execution Only (1-per-1 Berurutan):** DILARANG menjalankan 2 proses Blender atau TTS secara paralel. Selesaikan `Job 1 -> QC -> Bersihkan Temp -> Jeda 15 detik -> Job 2 -> dst.` agar RAM 24 GB tetap di bawah `40%` dan SSD `80 GiB` tetap lega.
2. **Zero Double-Lip Bug:**
   - Karakter yang `0%` bicara mulut di suatu episode (`Damar` di `SB01 Part 1`) **tidak dipasang** `attach_lipsync_mouth` (`c.ctrl = None`).
   - Karakter yang bicara mulut: saat `v <= 0.025`, seluruh mesh anak mulut (`LipRim`, `Cavity`, `Tongue`, `Teeth`) **wajib `hide_render = True`** (di-*bake* per frame). Warna `LipRim = skin_color * 0.64` (`roughness = 0.82`).
3. **Safe Male Voice Pitch:** Seluruh anchor pria wajib di rentang **`-18Hz` s/d `+6Hz`** (**DILARANG KERAS** `+70Hz`).
4. **Audio & Visual Gate sebelum Lanjut ke Video Berikutnya:**
   - Whisper Auto-QC `coverage >= 0.85` pada seluruh baris.
   - `ffmpeg ebur128` pada file `.mp4` final wajib **`True Peak <= -1.5 dBTP`** (`alimiter=limit=0.835` + `aac_at 320k`).
   - Contact sheet QC 12-frame wajib disimpan di `Output/QC/` tiap video agar besok pagi user tinggal cek 4 gambar ringkasan + 4 video MP4 matang!
