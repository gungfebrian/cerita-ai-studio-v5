# PROMPT EKSEKUSI KOMEDI · BANG ASEP V5 (JAMET COOL): "MIMPI DEMAM JAM TIGA SORE"

**ATURAN ANTI-TABRAKAN PARALEL (WAJIB CEK PERTAMA!):**
Sebelum menjalankan sintesis suara `VoxCPM2` atau `Blender`, cek dulu apakah ada proses `Blender` / `render_multishot.py` / `voices` dari antrean `Serial-Section-B` yang masih berjalan (`ps -axo pid,command | grep -iE 'blender|render_multishot|suara.sh' | grep -v grep`). Jika masih ada yang jalan, **TUNGGU sampai proses tersebut selesai penuh**, `sleep 15`, baru mulai eksekusi episode komedi ini (**DILARANG jalan paralel**)!

---

## SUMBER NASKAH & KONTRAK KOREOGRAFI RESMI
1. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Episode-03-Mimpi-Demam/Naskah-E03-MimpiDemam.md`
2. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Episode-03-Mimpi-Demam/E03_MimpiDemam_shots_and_beats_contract.json`
3. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/RULES-VISUAL-3D-SINEMA.md`
4. `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/RULES-SUARA-VOXCPM2.md`

---

## SPESIFIKASI PRODUKSI WAJIB (`Aura-Video/Episode-03-Mimpi-Demam/`)

1. **UPGRADE KARAKTER `ASEP V5 — JAMET COOL AURA FARMER`:**
   - Base Rig: `Studio/Master-Rigs/Master_Asep.blend` + Sandal Jepit Swallow 3D.
   - **Comma Hair Belah Tengah:** Dua lengkung poni hitam glossy bervolume terbelah rapi di tengah dahi (`Z ~ 1.96–2.08 m`).
   - **Kacamata Hitam Cengdem Tipis:** Bingkai persegi panjang ramping hitam mengkilap (`roughness = 0.08, coat = 1.0`) yang duduk agak turun di batang hidung (`dz = -0.028 m` di `Sh01–Sh04` & `Sh08` sehingga mata setengah ngantuknya mengintip keren di atas bingkai) — lalu di **`Sh05` (`L07`)** didorong naik halus ke `dz = 0.0 m` menggunakan jari telunjuk kanan Asep tepat sebelum Bass Drop!
   - **Kalung Rantai Perak Tipis:** Cincin rantai silver metalik (`metallic = 0.96, roughness = 0.14`) di leher kaos.
   - **HP Kentang Karet Gelang:** Smartphone layar retak yang diikat **2 karet gelang kuning** melingkari bodinya!
   - **Plester Kompres Demam (`Sh08`):** Strip biru kecil di dahi Asep yang mengintip tipis di balik poni comma hair pada `Sh08`.

2. **ZERO DOUBLE-LIP BUG & SAFE MALE VOICE PITCH:**
   - Setiap kali `v <= 0.025` (termasuk seluruh baris Narator dan `L02` Suara Tanah!), seluruh objek anak mulut tempelan (`LipRim`, `Cavity`, `Tongue`, `Teeth`) **WAJIB `hide_render = True`** (ter-*bake* per frame!) agar wajah kembali 100% bersih ke bibir pahatan asli KayKit! Warna `LipRim` wajib mengikuti `skin_color * 0.64` (`roughness = 0.82`), bukan putih/pink plastik.
   - Seluruh pitch anchor suara pria wajib di rentang `-14Hz` s/d `+6Hz` (reuse `studio_asep.wav` & `studio_dedi.wav`; untuk `tanah` beri efek filter telepon `350–3400 Hz`).
   - **Trik FYP Subtitel vs Suara:** Pastikan `tts_text` mengucapkan kata utuh sesuai `Naskah-E03-MimpiDemam.md` (`"bangsat"`, `"anjing"`, `"anjir"`, `"kocak"`, `"pinjol"`, `"ilmu padi"`), sedangkan PNG subtitel layar (`sub_id`) merender versi aman OCR (`[b*ngsat]`, `[anj*ng]`) persis seperti di naskah! Di Whisper `score`, tambahkan sinonim normalisasi bila diperlukan, dan pastikan rata-rata `coverage >= 0.85`.

3. **PROPERTI 3D MIMPI DEMAM (`Y_screen < 1180 px`) & MUSIK BASS DROP:**
   - **Telepon Tanah (`Sh01`, `Sh06`, `Sh08`):** Gagang telepon kabel merah klasik + kabel spiral muncul langsung dari retakan basah aspal (`asphalt_02` dengan `wet_puddles=True` & `BLENDER_EEVEE` Raytracing).
   - **Sepeda Bersarung + Awan Hujan Pribadi 1 Meter (`Sh02`, `Sh06`, `Sh07`):** Sepeda 3D diselimuti sarung kotak-kotak yang menggigil di bawah awan mendung kecil `1 meter` yang hanya menghujani sepeda itu saja! Saat Asep lewat menepuk stang sepeda di `Sh06`, awan kecilnya menunduk sungkem lalu lenyap!
   - **Kipas Angin Bahagia (`Sh03`, `Sh07`):** Kipas angin berdiri berputar anggun memakai kacamata hitam kecil di tengah cahaya senja keemasan & kelopak bunga beterbangan.
   - **Galon Air 19L Biru Transparan (`Sh04`):** Menggelinding dramatis melewati Dedi yang berlutut putus asa.
   - **Musik (`Studio/Assets-Music/true_aura_super_slowed_in_this_town.wav`):** Intro misterius pelan di `Sh01–Sh04` -> **VACUUM SILENCE DROP 0,40 detik** setelah `L06` -> **BASS DROP MELEDAK PENUH** tepat di awal `Sh06` saat Asep jalan *slow-motion* di bawah *volumetric purple-gold god-rays*!
   - **Seamless Loop:** Frame terakhir `Sh08` wajib menyambung 100% mulus ke Frame pertama `Sh01`!

4. **OUTPUT & QC GATE WAJIB:**
   - Render 8 shot via `Studio/Alat/render_multishot.py` (dibungkus `render_guard.py --rss-mib 2560 --min-free-gib 25`).
   - Mux subtitel dwibahasa + micro-header ke `Aura-Video/Episode-03-Mimpi-Demam/Output/Asep_Ep3_MimpiDemam_HD.mp4`.
   - Verifikasi `True Peak <= -1.5 dBTP` (`alimiter=limit=0.835` + `aac_at 320k`), buat `Output/QC/contact_sheet_e03_mimpidemam_12kf.png`, hapus `*_visual.mp4` bisu perantara, dan tambahkan hasilnya ke `/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/OVERNIGHT-RUN-REPORT.md`.
