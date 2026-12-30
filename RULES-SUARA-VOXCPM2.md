# RULES · Suara, Dubbing & Tata Audio Lokal (`VoxCPM2-4bit` 48 kHz)

**Berlaku untuk:** Seluruh film & episode di `Cerita-AI/` · **Status:** Aturan Wajib Produksi (hasil riset + uji dengar aktual).

## 1. Mesin & Kunci Identitas Suara (Karakter Baru = Suara Baru)
- **Mesin Utama:** `mlx-community/VoxCPM2-4bit` (Apache-2.0, native Bahasa Indonesia **48 kHz**, lokal gratis di Apple Silicon Metal lewat `.venv-voxcpm`).
- **Setiap Film & Karakter Baru Wajib Punya Suara Baru:** Dilarang mendaur ulang `ref_audio` tokoh dari film lain. Buat 1 klip jangkar (`<Nama>_Anchor.wav`) unik per tokoh, lalu kunci seluruh baris dialog tokoh tersebut dengan `ref_audio` + `instruct` emosi spesifik.
- **Kontras Suara Wajib:** Dalam satu adegan dua tokoh, pastikan tinggi nada, tempo, dan karakter suara kedua tokoh mudah dibedakan bahkan pada speaker ponsel mono.

## 2. Aturan Teks Anti-Slur / Anti-Oleng (`VoxCPM2` Punctuation Contract)
Temuan kritis dari uji dengar nyata V3 → V4:
1. **DILARANG MENULIS `...` (elipsis) DI DALAM TEKS INPUT TTS!**
   - `VoxCPM2` membaca `...` dengan memanjangkan vokal secara tidak wajar (*"Permisiii..."*, *"Nihhhh..."*).
   - **Solusi wajib:** Pecah jeda dramatis menjadi **dua klip kalimat terpisah** dengan tanda baca tegas (`.` / `!` / `?`), lalu sisipkan **hening nyata di Python** (`0.22–0.45 dtk`) saat mixing!
2. **Tanda Baca Menentukan Intonasi Akhir:**
   - Pernyataan tegas/berat/patah hati (mis. **`"Maaf. Kita putus."`**) WAJIB diakhiri **titik (`.`)**, tanpa partikel tanya seperti `"ya?"` yang membuat model terdengar seperti bertanya santai.
   - Kalimat tanya sopan/bingung (mis. **`"Permisi, Mbak Sari?"`**, **`"Maaf, memangnya kita pacaran?"`**) gunakan koma singkat + tanda tanya tunggal `?`.
3. **Pengucapan Nama Pendek / Singkatan:** Uji dengar panggilan 1 suku kata (mis. `Ri` vs `Rii`, singkatan huruf besar) agar TTS tidak mengejanya sebagai akronim (`"R.I."`).
4. **Monolog Batin (Internal Dialogue) vs Dialog Langsung:**
   - Baris monolog batin (`_VO_`) diberi sedikit kedekatan *close-mic* (dan tidak menggerakkan bibir karakter di layar).
   - Transisi dari monolog batin ke dialog langsung (*live convo*) dipisahkan oleh **jeda bersih `0.15–0.28 dtk`** dan perubahan energi/ruang (*reverb* ringan vs *dry close-mic*).

## 3. Desain Bunyi, Sensor Aman Algoritma & Mastering
- **Cache Per-Baris SHA-256 Wajib (`clips/cache.json`):** Hash setiap baris dari `model_id + anchor + instruct + text + fx`. Revisi 1 baris dialog hanya me-render ulang 1 baris tersebut (nol pemborosan GPU & tulis SSD).
- **Sensor Kata Kasar (Bila Genre Rant/Komedi Dewasa):** Untuk menjaga retensi autentik sekaligus menghindari *auto-suppression* TikTok/Reels, pakai sensor kreatif (*comic bleep* singkat `1 kHz` / *cut* pada konsonan akhir) + masker subtitel terbaca (`b*ngsat`, `anj*ng`), atau siapkan 2 stem (Raw vs Clean-Bleep).
- **Voice Memo / Telepon (`[FX: phone_memo]`):** Wajib filter *bandpass* `360–3400 Hz` + sedikit saturasi speaker mikro + *room hiss* tipis agar penonton langsung membedakan suara rekaman vs suara langsung.
- **Keheningan Dramatis (`DEAD_SILENCE`):** Saat *plot twist* / patah hati, matikan musik secara bersih (sisa ekor `150 ms` + ruang/angin tipis `-30 dB`). **DILARANG** memakai efek kartun `record-scratch` pada adegan serius.
- **Mastering Final:** Stereo **48 kHz**, 2-pass `ffmpeg loudnorm` ke **`-15.0 LUFS`**, *true peak* **`-1.0 dBTP`**, `-map_metadata -1`, plus ekspor `lipsync_30fps.csv` dari RMS aktual (tanpa menggerakkan bibir pada baris `_VO_`).
- **Uji Dengar Wajib:** Dilarang merender video penuh sebelum seluruh master audio didengar langsung dan bebas artikulasi oleng.

## 4. Pipeline Suara Super Manusia (Hybrid Studio Anchor) & Gate `Whisper` Auto-QC + Word-Level Highlight
Hasil R&D forensik V3–V4 ([`Aura-Video/V3-Bible/VOICE_RD_REPORT.md`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/V3-Bible/VOICE_RD_REPORT.md)) menetapkan 2 aturan wajib tambahan untuk seluruh produksi lokal maupun Cloud:

### A. Standar Suara Super Manusia (Anti-Artificial)
- **DILARANG mengkloning *anchor* buatan sintetik** (*pure Voice Design* tanpa audio kering referensi). Gunakan **Hybrid Studio Neural Anchor** (`edge-tts` MultilingualNeural kering: `Andrew`, `Hyunsu`, `Brian`, `William`) atau rekaman suara manusia asli 48 kHz kering → `VoxCPM2` (`cfg_value=2.0`, `inference_timesteps=20`).
- **WAJIB `instruct` akting BAHASA INDONESIA pendek (10–16 kata)** — dilarang memberi *prompt* bahasa Inggris panjang sebelum teks Indonesia karena merusak prosodi/aksen.
- **Pelindung Napas & Zero Destructive DSP:** Trim hening hanya di bawah **`-48 dB`** dengan pad **`100–140 ms`** agar helaan napas/desahan alami tetap utuh. Dilarang menumpuk `np.tanh` waveshaping, *ring-modulator* mainan, atau `np.interp` *time-stretch* pada vokal manusia. Tulis `"Woy"` (bukan `"Woi"`).

### B. Gate Otomatis `Whisper` (Auto-QC Naskah + Subtitel *Kinetic Word-Level Highlight*)
Skrip utilitas studio: [`Studio/Alat/whisper_qc_and_words.py`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Studio/Alat/whisper_qc_and_words.py) (mendukung `mlx-whisper` di Mac Apple Silicon & `faster-whisper` di Linux/Cloud GPU):
1. **Auto-QC Verifier Wajib (Sebelum Mixing):** Setiap klip TTS yang selesai digenerasi (`L01.wav..L18.wav`) WAJIB ditranskrip balik dengan Whisper (`language="id"`, `word_timestamps=True`) dan dibandingkan otomatis (*normalized token similarity / coverage*) terhadap `tts_text` naskah:
   - Jika ada kata yang **terpotong**, **hilang**, **halusinasi kata tambahan**, atau **salah pelafalan** (`coverage < 0.85`), sistem WAJIB otomatis menandai **`FAIL`** dan meregenerasi ulang klip tersebut dengan *seed* baru sebelum masuk tahap mixing!
2. **Ekspor `word_timestamps.json` (Subtitel *Kinetic Karaoke*):** Selain `timeline_*.json` (level kalimat), pipeline audio WAJIB mengekspor daftar *timestamp* presisi **per kata** (`[{"word": "Nyamuk", "start": 21.35, "end": 21.72}, ...]`) sehingga pembakar subtitel dapat menyorot kata yang sedang diucapkan secara *real-time* (warna aksen emas/pink) tepat di milidetik pengucapannya!
3. **Paritas 1:1 Subtitel Layar:** Teks yang tampil di layar WAJIB 100% cocok kata-per-kata dengan hasil audit Whisper + audio final (dilarang ada kalimat di layar yang tidak diucapkan oleh karakter).
4. **Gerbang True Peak MP4 Final Pasca-AAC (`≤ -1.5 dBTP`):** Audit `ebur128=peak=true` WAJIB dijalankan pada **FILE `.mp4` FINAL setelah encode AAC** (bukan hanya `.wav`!) — dilakukan otomatis oleh [`Studio/Alat/mux_subtitles_ffmpeg.py`](Studio/Alat/mux_subtitles_ffmpeg.py) dengan `alimiter=limit=0.835` + `aac_at 320k` (Mac) / `aac 320k` (Linux) agar *inter-sample peak* AAC (seperti temuan `+3.7 dBTP` pada V4) tidak pernah lolos lagi.

---

## 5. Kebijakan Pitch Fleksibel Berbasis Gender/Peran (`voice_f0_policy`) & Aturan Subtitel OCR-Safe TikTok (V5.1)

### A. Profil Pitch & F0 Berbasis Peran (`Studio/Master-Rigs/character_registry.json`)
Mode default adalah **`flexible_advisory`** — memilih rentang pitch sesuai profil karakter agar suara pria tidak melengking seperti chipmunk, namun tetap leluasa untuk karakter wanita, anak, monster, atau komedi absurd:

| Profil (`gender_profile`) | Rentang F0 Target | Rentang `edge-tts` Pitch | Penggunaan & Contoh |
| :--- | :---: | :---: | :--- |
| **`male`** | **`80–185 Hz`** | `-16Hz` s/d `+8Hz` *(target aman `-12Hz` s/d `+6Hz`)* | Narator, Damar (`-8Hz`), Om Aris (`-10Hz`), Bagas (`+4Hz`), Pak Hendra (`-10Hz`), Bang Asep |
| **`female`** | **`155–315 Hz`** | `-12Hz` s/d `+14Hz` | Ibu Damar (`Ava`, `-4Hz`), Sari (`Emma`, `+2Hz`), karakter wanita drama/komedi |
| **`any`** | **`40–500 Hz` (bebas)** | Tanpa batas kaku | Alien Commander, suara benda *fever-dream* (tanah/hujan/angin), anak-anak, atau komedi bergaya khusus |

### B. Aturan Subtitel OCR-Safe TikTok (`tts_text` Raw vs `sub_id` Tersensor)
Untuk menghindari *auto-suppression* oleh pemindai teks OCR layar TikTok/Reels/Shorts tanpa mematikan kelucuan atau naturalitas akting suara:
1. **Pemisahan Kontrak Dual-Field Wajib:**
   - **`tts_text`** (input audio `VoxCPM2` & pencocokan `Whisper`): Tulis pelafalan mentah/fonetik natural (mis. `"si si tivi"`, atau ucapan emosi/umpatan mentah sesuai arah sutradara dan opsi *bleep* 1 kHz bila dibutuhkan).
   - **`sub_id`** (teks yang dibakar ke layar oleh `mux_subtitles_ffmpeg.py`): Tulis bentuk bersih / OCR-safe — singkatan tampil rapi (`[CCTV]`, `e-Faktur`), dan kata sensitif/kasar disensor terbaca dengan tanda bintang (mis. `[b*ngsat]`, `[anj*ng]`, `[g*blok]`) agar tidak terkena penalti moderasi teks otomatis TikTok.
2. **Zona Aman Subtitel 9:16:** Pertahankan teks di zona aman `Y = 1300–1640 px` (properti *Chekhov* wajib di `Y < 1200 px`), maksimal 2 baris singkat per tampilan.
