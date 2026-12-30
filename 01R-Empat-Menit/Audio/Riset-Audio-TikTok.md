# Riset & Blueprint Audio TikTok/Reels — `01R · Empat Menit`

**Status:** Riset & cetak biru produksi (belum ada unduhan media, inferensi model, atau file WAV final yang dibuat).  
**Cakupan:** E01 *Rekor* (54 dtk) · E02 *Pulpen* (56 dtk) · E03 *Yang Mulai Duluan* (66 dtk) — total **176 dtk**.  
**Kepatuhan Aturan:** Patuh pada [`RULES-ANIMASI-3D.md`](../RULES-ANIMASI-3D.md) (RAM Mac 24 GB hemat, 1 proses berat serentak, nol unduhan sia-sia, nol API berbayar, `-map_metadata -1`, sumber audio orisinal/CC0/public domain).  
**Rujukan Internal:** [E01/Dubbing.md](../E01/Dubbing.md) · [E02/Dubbing.md](../E02/Dubbing.md) · [E03/Dubbing.md](../E03/Dubbing.md) · [E01/Naskah.md](../E01/Naskah.md) · [E02/Naskah.md](../E02/Naskah.md) · [E03/Naskah.md](../E03/Naskah.md) · [Produksi.md (01)](../../01-Dua-Puluh-Liter/Produksi.md) · [Suara-Indonesia.md](../../../work/Suara-Indonesia.md) · [Viral.md](../../../work/Viral.md).

---

## 1. Evaluasi Engine TTS Bahasa Indonesia & Rekomendasi Suara

Cek lokal (read-only): `/opt/homebrew/bin/ffmpeg` (**FFmpeg 9.0**) tersedia; paket Python `edge_tts`, `piper`, `torch`, `transformers`, `soundfile`, `numpy` **belum terpasang** di `/usr/bin/python3` (nol unduhan dilakukan pada tahap riset).

| Opsi | Suara Pria + Wanita | Lisensi & Hak Komersial | Jejak RAM / Mac 24 GB | Kecepatan & Kesiapan | Keputusan Studio |
|---|---|---|---|---|---|
| **2 Pemeran Manusia Indonesia** *(utama per `Suara-Indonesia.md`)* | ✅ Sari (24) & Bima (25) berinteraksi nyata | ✅ Jelas (kontrak izin rilis tertulis) | **0 MB** RAM model | Rekam 1 sesi bersih (WAV 48 kHz 24-bit mono) | **PILIHAN #1 untuk rilis final** — paling mampu memainkan pergeseran `"Ri"` → `"Mbak"` dan jeda napas. |
| **`alkhrzmy/qwen3-tts-0.6b-indonesian`** *(lokal)* | ⚠️ Hanya **1 speaker** (`indonesian_speaker`) | Bobot/kode **Apache-2.0**, namun asal dataset & izin suara pembicara belum dirinci | Tinggi untuk 0.6B (**~4–8 GB RAM/VRAM**, bobot repositori ~2,5 GB); belum diuji di macOS M-series | Lambat–sedang (CPU/MPS) | **Kandidat eksperimen lokal terbatas** (maks 1 peran jika lisensi dataset kelak jelas). Tidak cukup untuk duo Sari+Bima tanpa suara kedua. |
| **`edge-tts`** (`id-ID-GadisNeural` / `id-ID-ArdiNeural`) | ✅ Gadis (wanita) + Ardi (pria), paling natural di antara TTS gratis | ⚠️ **Wrapper GPLv3**, tetapi suara milik **Microsoft**. Endpoint tidak resmi Edge *Read Aloud* — **tidak memberi izin eksplisit komersial/monetisasi** & melanggar prinsip 100% offline/no-network | Sangat ringan (<100 MB RAM, inferensi cloud) | Sangat cepat | **BUKAN untuk rilis komersial/monetisasi final.** Hanya boleh dipertimbangkan jika Gung secara sadar menyetujui pemakaian *scratch/animatic* internal sementara (nonkomersial). |
| **Piper (`id_ID-news_tts-medium`)** | ⚠️ **1 speaker** (gaya *news* datar) | Engine **GPL-3.0**; dataset kartu suara **CC BY-NC-SA 4.0** (nonkomersial!) | **Sangat ringan (<1–2 GB RAM, CPU-only)** | Sangat cepat (real-time+) | **Tolak untuk seri monetisasi.** Hanya layak untuk uji teknis offline nonkomersial. |
| **Meta `mms-tts-ind`** (VITS) | ⚠️ **1 speaker** (datar) | Kode Apache-2.0; bobot **CC BY-NC 4.0** (nonkomersial!) | Ringan (~1–2 GB RAM, CPU) | Cepat | **Tolak untuk seri monetisasi.** Hanya arsip pembanding nonkomersial. |
| **`Wikidepia/indonesian-tts`** (Coqui/VITS) | ✅ 80+ speaker (Ardi, Gadis, Wibowo, daerah) | ❌ **Eksplisit "DO NOT USE FOR COMMERCIAL PURPOSES!"** (memuat sampel Azure & audiobook) | Sedang (~2–4 GB RAM) | Sedang | **TOLAK** untuk produksi/rilis publik. |

### Ringkasan Keputusan TTS
- **Untuk rilis final yang aman hak cipta & paling emosional:** **2 pemeran manusia dewasa penutur Indonesia** (selaras dengan `Suara-Indonesia.md`).
- **Jika wajib uji lokal mandiri tanpa cloud:** belum ada satu model open-source/Apache-2.0 murni Indonesia yang sekaligus menyediakan **dua suara berbeda (pria+wanita) + izin komersial 100% bersih** tanpa verifikasi tambahan. Untuk animatik/timing *scratch* internal saja, `edge-tts` (`id-ID-GadisNeural` untuk Sari, `id-ID-ArdiNeural` untuk Bima) adalah pembanding paling ringan & natural, **namun jangan dipakai untuk rilis komersial** dan ganti sebelum publikasi monetisasi.

---

## 2. Arahan Prosodi, Akting & Pemrosesan Suara (Sari & Bima)

Prinsip inti dari [`Viral.md`](../../../work/Viral.md) & [`Produksi.md`](../../01-Dua-Puluh-Liter/Produksi.md): **jangan ganti warna dasar suara saat lupa** — yang berubah hanya jarak sosial, tempo, napas, dan sapaan (`"Ri"`/`"Bim"` ↔ `"Mbak"`/`"Mas"`).

| Parameter | Sari (24) — Peran Kiri | Bima (25) — Peran Kanan |
|---|---|---|
| **Karakter Vokal** | Dewasa muda, register tengah-terang (tanpa melengking), hangat & cekatan. | Dewasa muda, register tengah-hangat, sedikit santai, bukan tipe penyiar/berat. |
| **Tempo & Jeda** | Sedikit cepat saat mengalihkan takut (`E01 00.1–03.8`, `E02 20.7–23.2`). Berhenti **0,3–0,5 dtk** sebelum kata rapuh (`"dua tahun"` di E03 `26.5–30.5`). | Sedikit tenang & kaku saat sopan (`"Mbak… Sari, ya?"`). Tidak menggurui, tidak mengejek. |
| **Gaya Bahasa & Uji Lafal** | Wajib alami untuk: `"tuh"`, `"nggak"`, `"kusiapin"`, `"Bim"`, `"doang"`. Jangan dibaca baku. | Wajib alami untuk: `"Ri"`, `"nggak"`, `"nyamperin"`, `"nyontek"`, `"muterin"`. Tulis angka sebagai kata pada naskah TTS/rekam. |
| **Pergeseran Jarak** | `"aku/kamu"` (akrab, E01 awal & kilas balik E03) → `"saya/Mas"` (jarak, E03 `03.6–05.6` & bus `51.2–65.6`). | `"Ri/aku"` (akrab) → `"Mbak/saya"` (orang asing sopan). Beri **1 tarikan napas pendek ragu** sebelum `"Mbak"` di E01 `35.2`. |
| **EQ Speaker Ponsel** *(dialog langsung)* | HPF `90 Hz` (12 dB/oct) · Cut lembut `320 Hz (-2 dB)` · Presence boost lebar `2,2–3,2 kHz (+2 dB)` · De-ess halus `5,5 kHz` · Low-pass halus `11 kHz` agar tidak tajam di speaker HP. | HPF `85 Hz` (12 dB/oct) · Cut lembut `280 Hz (-2 dB)` · Presence boost `1,8–2,8 kHz (+2 dB)` · De-ess `5 kHz` · Low-pass `10,5 kHz`. |

### Pengaturan EQ **Rekaman Pesan Suara Ponsel (Voice Memo)**
Diterapkan **hanya** pada:
- **E01 `45.1–50.2`** — Bima (rekaman): *"Ri, ini aku. Yang tadi pagi."* / *"Kita putus, ya."*
- **E02 `41.8–52.7`** — Sari (rekaman): *"Bim. Aku keterima kerja…"* / *"kamu yang putusin aku, ya."*

| Filter (`ffmpeg` / DAW) | Nilai Target | Tujuan Artistik |
|---|---|---|
| **High-Pass (Bandpass bawah)** | `320–380 Hz` (18–24 dB/oct) | Menghilangkan kehangatan dada sehingga jelas terdengar dari speaker ponsel kecil. |
| **Low-Pass (Bandpass atas)** | `3,4–3,8 kHz` (18 dB/oct) | Karakter tipis rekaman telepon/memo lokal tanpa menusuk telinga. |
| **Mid-Hump kecil** | `1,6 kHz (+2,5 dB, Q 1.2)` | Memastikan konsonan (`"putus"`, `"keterima"`) tetap terbaca jelas pada volume 50% ponsel. |
| **Noise Floor Rekaman** | E01: desis mikrofon tipis `-44 dBFS` · E02: **desis kipas kamar** `-38 dBFS` (mulai **`41.55`**, **0,25 dtk sebelum** gambar ponsel sesuai `E02/Naskah.md`). | Penanda ruang pribadi tanpa efek radio/distorsi berlebihan. |
| **Kompresi & Reverb** | Ratio `3:1`, attack `5 ms`, release `80 ms`, **kering (tanpa reverb panjang)**. | Terdengar dekat seperti pesan dari kamar sebelah (`E01/Dubbing.md`). |

*(Aturan `Produksi.md`: **JANGAN** tempel filter telepon/radio pada kilas balik E03 `09.3–19.8` — bedakan masa lewat suara ruang/angin dan hilangnya bunyi mesin bus.)*

### Standar Mix & Loudness TikTok/Reels
- **Master Kerja:** WAV PCM **48 kHz / 24-bit**, dialog di **center mono** (`pan=mono`), ambiens tipis stereo.
- **Target Loudness Final:** **−15 LUFS terpadu** (rentang aman −16 s.d. −14 LUFS; platform TikTok/Reels melakukan *downward normalization* di sekitar −14 LUFS).
- **True Peak Ceiling:** **−1,0 dBTP** (mencegah distorsi antar-sampel saat re-encode AAC 128–256 kbps).
- **Dynamic Music Ducking:** Sidechain dari bus dialog ke bus musik: **−18 s.d. −24 dB** di bawah dialog (saat dialog aktif musik hanya menjadi bayangan halus di `-32 s.d. -38 dBFS`; saat *bloom* di jeda tanpa dialog boleh naik ke `-12 s.d. -14 dB` di bawah dialog). Attack `35–60 ms`, Release `350–600 ms`.
- **Perintah `ffmpeg` normalisasi & pembersihan metadata (lokal, hemat RAM):**
  ```bash
  /opt/homebrew/bin/ffmpeg -i mix_raw.wav -af "loudnorm=I=-15:TP=-1.0:LRA=9" -ar 48000 -c:a pcm_s24le mix_master.wav
  # Saat mux ke MP4 (tambahkan -map_metadata -1 sesuai RULES-ANIMASI-3D.md):
  /opt/homebrew/bin/ffmpeg -i video.mp4 -i mix_master.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -ar 48000 -map_metadata -1 -shortest out_final.mp4
  ```
- **QC Wajib:** Dengarkan di **speaker ponsel volume 50%**, **earphone**, **mode mono**, dan **tanpa suara (cek SRT)** sebelum rilis.

---

## 3. Peta Musik & **Dead Silence** (E01 · E02 · E03)

Gunakan **1 motif felt piano sangat minimalis** (nada lembut, tempo lambat, ruang napas lebar — cocok untuk romansa sunyi). **Tidak ada string orkestra/dramatis berlebihan.**

### E01 · *Rekor* (54,0 dtk)
| Rentang (dtk) | Status Musik | Level Relatif | Catatan Dramatik |
|---|---|---|---|
| `00.0–06.9` | **TANPA MUSIK (Cold Open Hook)** | `-∞` | Hook audio = klik stopwatch (`00.05`) + lelucon *"Empat menit."* Bersih agar kalimat pembuka langsung menusuk di feed TikTok. |
| `07.0–16.5` | Masuk *felt piano* hangat tipis | Duck `-20 dB` saat dialog | Mulai saat aturan & amplop muncul. *Bloom* tipis `-14 dB` di jeda `10.4–10.7` dan `12.7–13.0`. |
| `17.2–24.8` | Melambat / tinggal 1–2 nada tahan | Duck `-22 dB` | Saat Sari *"Kalau aku berangkat, kamu makan sama siapa?"*. |
| **`24.9–26.2`** | **STOP / DEAD SILENCE** | **`-∞`** | Memotong bersih agar **2 klik pelat + air `25.6`** terdengar jernih tanpa tertutup musik. |
| `26.3–34.4` | Piano masuk kembali (melankolis ringan) | Duck `-19 dB` di VO · *Bloom* `-12 dB` pada `29.6–30.0` | Mengiringi elipsis `00.00 → 03.58` dan VO Sari (*"sampai dia ngajak kenalan"*). |
| **`34.5–54.0`** | **DEAD SILENCE (SELURUH MUSIK MATI)** | **`-∞`** | Potong cepat (`fade 80 ms`) tepat sebelum `35.2` **"Mbak… Sari, ya?"**. Tetap **NOL musik** selama uluran pulpen (`37.5–40.3`), pesan suara Bima (`45.1–50.2`, termasuk jeda napas `47.3–48.0` sebelum *"Kita putus, ya."*), *"Maaf… kita pacaran?"* (`50.6–53.5`), sampai **pulpen jatuh (`53.6–54.0`)**. |

### E02 · *Pulpen* (56,0 dtk)
| Rentang (dtk) | Status Musik | Level Relatif | Catatan Dramatik |
|---|---|---|---|
| `00.0–12.8` | **TANPA MUSIK** | `-∞` | Biarkan penonton mendengar gesek struk, *"Dua belas kali, Bim."*, dan stopwatch mati di `06.43`. |
| `12.9–27.6` | *Felt piano* tipis lembut masuk | Duck `-20 dB` · *Bloom* `-13 dB` pada `16.6–17.2` & `27.6–28.2` | Masuk saat tawa kecil patah Sari (*"Lupanya. Mutusin aku baru sekali ini."*) dan mengiringi telur asin + instruksi lama. |
| `28.2–35.7` | Hangat tapi rapuh (tahan akor terbuka) | Duck `-19 dB` · *Bloom* `-12 dB` pada `35.7–36.2` | Saat Sari sadar Bima nyontek (*"Kayaknya saya takut Mbak keburu pulang."*). |
| `36.2–41.3` | Melemah cepat menuju diam | Duck `-22 dB` → *fade out* di `41.0–41.3` | Menyiapkan pengungkapan rekaman Sari. |
| **`41.4–56.0`** | **DEAD SILENCE (SELURUH MUSIK MATI)** | **`-∞`** | `41.55` dimulai **desis kipas kamar** (0,25 dtk pre-lap). Seluruh pesan suara Sari (`41.8–52.7`) dan pengakuan *"Aku nggak nyangka dia beneran mau."* (`53.0–55.6`) **wajib 100% tanpa musik**. |

### E03 · *Yang Mulai Duluan* (66,0 dtk)
| Rentang (dtk) | Status Musik | Level Relatif | Catatan Dramatik |
|---|---|---|---|
| `00.0–12.4` | **TANPA MUSIK** | `-∞` | Ketuk tumpul penolakan pelat + mesin bus mulai hidup + pembuka dingin *"Sehari sekali, Mas."* & cut ke 12 minggu lalu (`08.8`). |
| `12.5–19.9` | *Felt piano* / petikan gitar lembut hangat (segar, bukan sedih) | Duck `-18 dB` | Saat pasangan lama tertawa santai di kilas balik (*"Aku tulis aja…"*). **Cut keras tepat di `20.0`** bersama bunyi amplop ditutup! |
| `20.0–26.1` | 1 akor piano sunyi masuk tipis | Duck `-22 dB` | Saat Sari kembali ke sore dan menjelaskan batas menunggu. |
| **`26.2–31.1`** | **DEAD SILENCE (SELURUH MUSIK MATI)** | **`-∞`** | Tahan napas `26.3–26.5` lalu *"aku masih ingat rasanya jadi pacarmu dua tahun."* (`26.5–30.5`) — **tanpa musik** agar patahan suara terasa mentah (`Produksi.md`: pertahankan pengakuan tanpa musik). |
| `31.2–40.3` | Akor piano sangat tipis & pelan | *Bloom* `-14 dB` di `33.7–34.0` · Duck `-22 dB` di dialog | Saat Sari memutuskan *"Aku mau beli satu kursi lagi."* dan memberi pilihan *"Kenalan aja, kalau mau."* |
| **`40.4–66.0`** | **DEAD SILENCE (TANPA MUSIK BESAR / NOL MUSIK)** | **`-∞`** | **2 klik pelat identik E01** → air jatuh **`40.8`** → serah karcis & desis pintu bus (`41.5–50.8`) → kabin bus **`51.0–66.0` hanya tombol stopwatch, napas, roda bus, pulpen berpindah, dan tawa**. Uji versi tanpa musik terlebih dahulu sesuai `Produksi.md` & `E03/Naskah.md`. |

---

## 4. Lembar Isyarat Foley & Ambiens (Lengkap + Sinkron Naskah)

**Kunci Kontinuitas Penting (`Produksi.md`):** File rekaman **2 klik pelat** (`0,18 dtk` jeda antara kait logam kecil dan bunyi tutup kaleng rendah) **WAJIB IDENTIK** pada E01 `~25.2` dan E03 `~40.4`.

### E01 · *Rekor* (54,0 dtk)
| Detik | Lapis | Isyarat Bunyi | Sumber / Teknik | Level Target |
|---|---|---|---|---|
| `00.0–54.0` | Ambiens | Angin pesisir garam sangat tipis (kurangi ke `-46 dB` saat `35.0–35.4` & `48.0`) | Freesound CC0 coastal wind (HPF `140 Hz`, LPF `6 kHz`) | `-36 s.d. -40 dBFS` |
| `00.05` | Foley | Klik tombol stopwatch (`00.00`) — pembuka hook | Mekanikal klik pendek (stapler/timer dipangkas <80 ms) | `-16 dBFS` |
| `07.4` | Foley | Kait loket terbuka ringan | Metal latch tap tipis | `-22 dBFS` |
| `10.0–12.5` | Foley | Gesek halus tepi amplop di saku kemeja | Paper rustle pendek, bandpass `400 Hz–5 kHz` | `-26 dBFS` |
| `25.20` & `25.38` | Foley **KUNCI** | **Dua klik pelat tembaga** (selang **0,18 dtk**) — *bawa ke E03!* | Kait logam kecil + tutup kaleng lebih rendah | `-14 dBFS` |
| `25.6–30.5` | Foley | **Air jatuh ke jeriken plastik kosong → resonansi naik** | Water pour CC0 (`FreqMan` jug + sweep resonant EQ `260→520 Hz`) | `-18 dBFS` (turun saat VO `26.3`) |
| `26.1` | Foley | Satu ketuk tombol stopwatch | Identik `00.05` | `-18 dBFS` |
| `30.5–35.0` | Ambiens | Jembatan aliran air menyatu ke angin bangku (elipsis `00.00→03.58`) | Crossfade halus 1,5 dtk | `-34 dBFS` |
| `34.6` | Foley | Amplop dibuka & kertas foto dibalik | Paper rustle tipis | `-22 dBFS` |
| `37.4` | Foley | Tap ringan pulpen terulur (tahan napas) | Soft plastic/click | `-26 dBFS` |
| `44.9` | Foley | Tap layar ponsel memulai pesan suara | Soft UI/screen tap (sintesis pendek) | `-24 dBFS` |
| `45.1–50.2` | Voice Memo | Desis kamar tipis + rekaman Bima (bandpass `350–3600 Hz`) | Filtered Bima voice + pink noise tipis | `-16 LUFS` lokal |
| **`53.6–54.0`** | Foley **AKHIR** | **Pulpen jatuh** ke bangku/tanah lalu diam | Pen drop CC0 (potong 1 pantulan plastik keras) | `-15 dBFS` |

### E02 · *Pulpen* (56,0 dtk)
| Detik | Lapis | Isyarat Bunyi | Sumber / Teknik | Level Target |
|---|---|---|---|---|
| `00.0–41.4` | Ambiens | Angin pesisir pagi tipis (lebih tenang dari E01) | Sama seperti E01 (kontinuitas lokasi) | `-38 dBFS` |
| `00.2–03.0` | Foley | Kuku meratakan lipatan kertas struk lama | Paper rustle + high-mid rub (`2–6 kHz`) | `-24 dBFS` |
| `06.8` | Foley | Struk putih baru ditaruh di atas 11 struk lama | Crisp paper slap lembut | `-22 dBFS` |
| `07.1` | Foley | Klik stopwatch dimatikan (`06.43`) | Identik klik E01 `00.05` | `-19 dBFS` |
| `10.5–12.0` | Foley | **Bangku kayu berderit** saat Bima bergeser | Wood creak pendek (low-mid `150–600 Hz`) | `-24 dBFS` |
| `17.5–21.5` | Foley | **Gesek daun pisang & kertas** bergantian (membelah telur asin) | Leaf rustle lembut + kertas kartu | `-25 dBFS` |
| `28.0` | Foley | **Pelubang tiket** kering seperti staples (`karcis biru`) | Stapler CC0 (pangkas jadi 1 klik kering) | `-17 dBFS` |
| `35.9` | Foley | Tap kecil pulpen ditarik Sari ke pangkuan | Soft plastic brush | `-28 dBFS` |
| `41.4` | Foley | Tap layar ponsel memutar `PENGINGAT DARI SARI` | Identik E01 `44.9` | `-24 dBFS` |
| **`41.55–52.7`** | Ambiens VM | **Desis kipas kamar** (mulai **0,25 dtk sebelum** gambar ponsel `41.8`!) | Sintesis `ffmpeg` pink/brown noise + gentle hum `120 Hz` | `-38 dBFS` |
| `41.8–52.7` | Voice Memo | Rekaman Sari (bandpass `350–3600 Hz`) | Filtered Sari voice | `-16 LUFS` lokal |
| `55.6–56.0` | — | Diam bersih setelah *"dia beneran mau."* (jam sudah mati) | Tanpa efek penutup tambahan | `-40 dBFS` → cut |

### E03 · *Yang Mulai Duluan* (66,0 dtk)
| Detik | Lapis | Isyarat Bunyi | Sumber / Teknik | Level Target |
|---|---|---|---|---|
| `00.0–08.7` | Ambiens | Angin sore lebih kering + **mesin bus idle jauh** | Bus engine CC0 (LPF `450 Hz`, pelan) | `-34 dBFS` |
| `00.08` | Foley **KUNCI** | **Satu ketuk tumpul penolakan** (bukan 2 klik!) | Low muted knock (`120–300 Hz`), kontras E01 | `-15 dBFS` |
| `08.8–09.3` | Transisi | **Bangku kayu + atap berderit** masuk kilas balik *12 MINGGU LALU* | Wood creak pendek | `-22 dBFS` |
| `09.3–19.9` | Ambiens FB | Angin siang lebih terbuka (**tanpa suara mesin bus**, tanpa efek radio!) | Coastal wind bersih | `-36 dBFS` |
| `14.0–17.5` | Foley | Gores pulpen menggambar di kartu + daun telur halus | Pen scratch tipis | `-27 dBFS` |
| **`20.0`** | Foley / Cut | **Amplop ditutup — memotong keras suara kilas balik!** | Crisp paper fold/flap, bus idle sore langsung kembali | `-18 dBFS` |
| `20.0–40.4` | Ambiens | Angin sore + mesin bus idle menjauh tipis | Identik `00.0–08.7` | `-36 dBFS` |
| `40.40` & `40.58` | Foley **KUNCI** | **Dua klik pelat tembaga — IDENTIK dengan E01 `25.20`/`25.38`** | Re-use file yang persis sama! | `-14 dBFS` |
| **`40.8–45.0`** | Foley | **Air jatuh ke jeriken kedua** (tanpa tali merah) | Re-use base E01 `25.6`, diturunkan tipis di bawah dialog `41.5` | `-19 dBFS` |
| `49.5` | Foley | **Pelubang tiket** kering (identik E02 `28.0`) | Re-use stapler CC0 | `-18 dBFS` |
| `50.3–51.0` | Foley | **Desis pintu bus pneumatik** membuka/menutup | Short bandpass white-noise hiss sweep (`1–5 kHz`) | `-20 dBFS` |
| `51.0–66.0` | Ambiens | **Kabin bus berjalan** (gemuruh ban/roda lembut) | Freesound CC0 `INSIDE BUS.wav` (HPF `95 Hz`, LPF `2,5 kHz` agar ramah HP) | `-32 dBFS` |
| `51.1` | Foley | Klik stopwatch Bima mulai (`00.00`) | Identik E01 `00.05` | `-18 dBFS` |
| `53.8` | Foley | Klik stopwatch berhenti (**`00.06`**) + pulpen berpindah tangan | Identik + brush ringan | `-17 dBFS` |
| `62.6–66.0` | Dialog/End | Napas & tawa ringan Sari + roda bus → potong di tawa | Bersih, **tanpa musik** | `-15 LUFS` mix |

---

## 5. Sumber Terverifikasi Open-Source / CC0 & Daftar Sintesis Lokal

Seluruh URL di bawah terverifikasi langsung dari hasil pencarian. Untuk item tanpa URL kanonikal di ringkasan pencarian (seperti *pneumatic hiss* atau *pen drop tunggal*), gunakan filter **`Creative Commons 0`** di [freesound.org](https://freesound.org) atau **sintesis lokal nol-unduhan** via `ffmpeg lavfi`.

### SFX & Ambiens (Freesound — Lisensi **CC0 / Public Domain**)
| Kebutuhan | Aset Terverifikasi | Lisensi | Tautan |
|---|---|---|---|
| Angin & pantai/laut | *Ocean Beach and Waves Ambience* — SecureSubset (96 kHz/24-bit, 14+ mnt; potong hanya 15 dtk!) | CC0 | https://freesound.org/people/SecureSubset/sounds/860010/ |
| Angin laut mentah | *sea waves and wind.wav* — aninaninanina | CC0 | https://freesound.org/people/aninaninanina/sounds/603417/ |
| Angin pantai berlapis | *Wind on Beach* — BrandonNyte | CC0 | https://freesound.org/people/BrandonNyte/sounds/128362/ |
| Ombak bersih | *Ocean Waves.wav* — Noted451 | CC0 | https://freesound.org/people/Noted451/sounds/531015/ |
| Ombak pagi + burung jauh | *Gentle ocean waves birdsong and gull.WAV* — jackmichaelking | CC0 | https://freesound.org/people/jackmichaelking/sounds/518637/ |
| Air dituang ke wadah plastik (~2L) | *waterjugdrips.wav* — FreqMan | CC0 | https://freesound.org/people/FreqMan/sounds/33423/ |
| Air dituang ember | *Water Pouring Out of Bucket* — Breviceps | CC0 | https://freesound.org/people/Breviceps/sounds/511211/ |
| Cipratan wadah plastik | *water_splash_10shots.wav* — vibe_crc | CC0 | https://freesound.org/people/vibe_crc/sounds/53235/ |
| Detik jam / referensi klik | *Loopable Ticking Clock* — OwlStorm | CC0 | https://freesound.org/people/OwlStorm/sounds/201403/ |
| Detik jam 1 menit | *1min Clock Ticking* — bulkmoerls | CC0 | https://freesound.org/s/792683/ |
| Pelubang tiket / klik mekanis | *Stapler usage* — CS279 | CC0 | https://freesound.org/people/CS279/sounds/235505/ |
| Pelubang tiket alternatif | *Stapler 2* — Geoff-Bremner-Audio | CC0 | https://freesound.org/people/Geoff-Bremner-Audio/sounds/753330/ |
| Pelubang tiket alternatif | *Stapler.wav* — jbrooks713 | CC0 | https://freesound.org/people/jbrooks713/sounds/636228/ |
| Kabin bus / mesin / kertas / pulpen | Gunakan filter `License: Creative Commons 0` di Freesound untuk kata kunci: `INSIDE BUS.wav` (rengidiego), `Bus engine looped` (yurkobb), `Paper drawn with rustle` (Mafon2), `rustling paper.wav` (keweldog), `Pens Falling` (cb9382). | CC0 *(cek lencana di halaman saat unduh)* | https://freesound.org *(verifikasi lencana sebelum unduh)* |

### Musik Latar Underscore (CC0 / Public Domain)
| Kebutuhan | Aset Terverifikasi | Lisensi | Tautan |
|---|---|---|---|
| Felt/soft piano minimalis | *Minimal Vintage Relaxing Meditative Ambient Piano Soundscape in C minor* — bassimat | CC0 | https://freesound.org/people/bassimat/sounds/796859/ |
| Piano emosional lembut | *Emotional Piano* — Migfus20 | CC0 | https://freesound.org/people/Migfus20/sounds/751794/ |
| Loop piano melankolis | *Melancholic Piano Loop* — rom2014 | CC0 | https://freesound.org/people/rom2014/sounds/191834/ |
| Piano klasik Public Domain (Satie/Chopin/Debussy) | Koleksi **Musopen** di **Wikimedia Commons** (`Category:Musopen`) — **perhatian:** komposisi PD ≠ rekaman otomatis PD; cek tiap halaman file untuk CC0 vs CC-BY! | Cek per file (CC0 / PD / CC-BY) | https://commons.wikimedia.org/wiki/Category:Musopen *(via Musopen/Wikimedia Commons)* |

### Opsi **Nol-Unduhan** (Sintesis Prosedural Lokal via FFmpeg 9.0)
Untuk desis kipas kamar E02 (`41.55`), desis pintu bus pneumatik E03 (`50.3`), dan bunyi klik cadangan, **tidak perlu mengunduh file eksternal** — cukup bangkitkan lokal (100% orisinal, <30 MB RAM, instan):
```bash
# Desis kipas kamar E02 (12 dtk, pink noise lembut + hum listrik halus)
/opt/homebrew/bin/ffmpeg -f lavfi -i "anoisesrc=color=pink:amplitude=0.06:duration=12,highpass=f=180,lowpass=f=2400" -ar 48000 -c:a pcm_s24le fan_room_e02.wav
```

---

## 6. Checklist Lisensi, Anti-Leak & Efisiensi RAM (Mac 24 GB)

- [ ] **Satu suara, satu identitas:** catat pemeran/model, izin tertulis (hak sosial media + komersial), dan versi file di `Audio/Voice/`. Jangan pernah mengkloning suara kreator viral.
- [ ] **Zero Waste Downloads:** jangan mengunduh file 14 menit utuh jika cukup memotong 15 dtk — atau hapus sumber mentah besar setelah trim WAV 48 kHz 24-bit selesai. Total folder `Audio/` target **< 150 MB**.
- [ ] **Komputasi Serial (`RULES-ANIMASI-3D.md`):** jika kelak menjalankan TTS/Rhubarb lokal, jalankan **1 proses audio pada satu waktu**, tutup proses setelah WAV tersimpan, **baru** jalankan render 3D Swift/Metal (`render_guard.py --rss-mib 2048`).
- [ ] **Zero Paid APIs / Subscriptions:** tidak memakai ElevenLabs berbayar, Azure Speech berbayar, atau musik berlangganan.
- [ ] **Privasi & Metadata Bersih:** selalu sertakan `-map_metadata -1` saat mux audio + video ke MP4 final; simpan master bersih tanpa musik (`Mix/*_NOMUSIC.wav`) dan versi musik tipis (`Mix/*_FINAL.wav`) terpisah.
- [ ] **Validasi Ponsel 3-Uji (`Viral.md` & `Produksi.md`):**
  1. Uji apakah pergeseran `"Ri"` → `"Mbak"` (E01 `35.2`) dan `"aku"` → `"Mas"` (E03 `03.6`) terbaca jelas tanpa melihat gambar.
  2. Bandingkan bunyi **2 klik pelat** E01 `25.2` berdampingan dengan E03 `40.4` (harus identik!).
  3. Putar di speaker ponsel 50% volume: pastikan **dead silence** tepat sebelum `"Mbak… Sari, ya?"`, `"Kita putus, ya."`, `"dua tahun"`, dan bus `51.0–66.0` bebas distorsi (`-15 LUFS`, `-1.0 dBTP`).
