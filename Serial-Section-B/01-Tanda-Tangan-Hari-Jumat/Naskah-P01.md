# NASKAH PRODUKSI PART 1 · "JANGAN HENTIKAN ORANG SERAKAH"

**Serial:** Section B #01 — *Tanda Tangan Hari Jumat* (`Part 1 / 10`)  
**Target Durasi:** `74,0 detik` (`1.776 frame @ 24 fps`, dipecah menjadi **8 Shot Multi-Shot V5**: `Sh01..Sh08`)  
**Kontrak TTS:** `0%` tanda `...`, `0%` kata ALL-CAPS di `tts_text`. Semua jeda dramatis menggunakan hening nyata Python (`pause_after_sec`).

---

## Peta 8 Shot Multi-Shot V5 & Baris Suara (`L01–L16`)

### SHOT 01 (`00:00 – 00:06.5` · `Flash-Forward Hook Paradoks`)
- **Micro-Header Atas:** `BELUM 40 HARI`
- **Visual & Properti (`Y < 1200 px`):** Ruang kantor garasi malam hujan. Di atas meja kayu (`Y ≈ 980 px`, aman di atas subtitel!), tangan **Damar** mendorong map akta bermaterai & pena ke arah **Om Aris** yang memakai jam tangan emas. Di sudut meja belakang terlihat **printer kantor dengan 3 lembar kertas di baki** (*Chekhov #1*).
- **Kamera (`camera_rig_cinema.py`):** `preset_parallax_truck` (`45 mm`, geser samping kanan `18 cm` melewati *foreground* cangkir kopi dingin, DOF `f/2.8`).
- **Audio & Subtitel:**
  - **`L01` · Narator** *(instruct: `"Suara narator pria tenang, dingin, misterius, tempo rapat tanpa terburu-buru"`)*
    - `tts_text`: `"Belum genap empat puluh hari ayahnya dimakamkan, Damar menyerahkan seluruh garasi ekspedisi keluarganya ke pamannya sendiri."`
    - `sub_id`: `Belum genap [40 hari] ayahnya dimakamkan, / Damar menyerahkan garasi keluarganya.`
    - `sub_en`: *Less than forty days after his father's burial, Damar handed over the family fleet.*
    - `pause_after_sec`: `0.25`

### SHOT 02 (`00:06.5 – 00:13.8` · `Payoff Flash-Forward + VHS Rewind`)
- **Micro-Header Atas:** `TINTA ITU KERING` → `<< MUNDUR 48 JAM`
- **Visual:** *Close-up* Om Aris tersenyum lebar membubuhkan tanda tangan di lembar ketiga. Potong cepat ke wajah tenang Damar berkacamata tipis — sudut bibirnya naik sangat tipis. Detik `00:12.2`: layar membeku **`|| PAUSE`** lalu efek **`<< REW` VHS Glitch** + suara pita berputar mundur!
- **Kamera:** `preset_snap_crash_zoom` (`38 mm → 72 mm` ke mata tenang Damar, `dutch_deg = -3.0`).
- **Audio & Subtitel:**
  - **`L02` · Narator** *(instruct: `"Suara narator pria berat dan tajam, menekan kata terakhir dengan tenang"`)*
    - `tts_text`: `"Pamannya mengira dia menang gratis. Padahal begitu tanda tangan itu kering, justru rumah pribadi pamannya yang ikut terjerat utang satu koma empat miliar."`
    - `sub_id`: `Pamannya mengira dia [menang gratis]. Padahal begitu kering, / [rumah pamannya] ikut terjerat utang [Rp 1,4 miliar].`
    - `sub_en`: *His uncle thought he won for free. Once dry, a 1.4-billion debt locked onto his uncle's own home.*
    - `pause_after_sec`: `0.35` *(SFX: `VHS_PAUSE_CLICK` + `REWIND_WHOOSH`)*
  - **`L03` · Narator** *(instruct: `"Suara narator pria tenang mengajak mundur waktu"`)*
    - `tts_text`: `"Tapi kita mundur dulu, ke Rabu malam saat semuanya terbongkar."`
    - `sub_id`: `Tapi kita [mundur dulu], / ke Rabu malam saat semuanya terbongkar.`
    - `sub_en`: *But let's rewind to Wednesday night, when it all came out.*
    - `pause_after_sec`: `0.30`

### SHOT 03 (`00:13.8 – 00:24.5` · `Rabu Malam: Lembur Pajak & Bukti e-Faktur`)
- **Micro-Header Atas:** `SELISIH SOLAR`
- **Visual:** Rabu pukul `21:40`. Hujan rintik di luar kaca garasi (*wet asphalt puddles* `asphalt_02` + `EEVEE Raytracing` memantulkan lampu jalan kuning). Di ruang arsip kecil yang lampunya redup, Damar membuka layar laptop pajak **e-Faktur** (`Y ≈ 860 px` — *Chekhov #2*). Dua baris nomor rekening menyala kontras.
- **Kamera:** `preset_ots_reverse` dari balik bahu kiri Damar ke layar laptop (`52 mm`, `f/2.6`, 2-lapis *handheld breathing*).
- **Audio & Subtitel:**
  - **`L04` · Narator** *(instruct: `"Suara narator pria serius, ritme investigasi pelan namun padat"`)*
    - `tts_text`: `"Malam itu garasi harusnya sudah kosong. Damar lembur sendirian merapikan arsip pajak mendiang ayahnya."`
    - `sub_id`: `Malam itu garasi harusnya kosong. / Damar lembur merapikan [arsip pajak] ayahnya.`
    - `sub_en`: *The garage should have been empty. Damar stayed late sorting his late father's tax files.*
    - `pause_after_sec`: `0.20`
  - **`L05` · Narator** *(instruct: `"Suara narator pria fokus, menyorot petunjuk penting"`)*
    - `tts_text`: `"Buku kas hitam di laci ayahnya memang hilang sejak malam ayahnya wafat. Tapi si pencuri lupa satu hal. Faktur pajak tercatat di server online."`
    - `sub_id`: `[Buku kas hitam] ayahnya memang hilang. / Tapi faktur pajak tercatat di [server online].`
    - `sub_en`: *His father's black ledger was gone. But tax invoices live on the online server.*
    - `pause_after_sec`: `0.25`

### SHOT 04 (`00:24.5 – 00:34.0` · `Kecocokan Kode Cabang Rekening`)
- **Micro-Header Atas:** `REKENING SIAPA?`
- **Visual:** *Macro insert* jari Damar menunjuk kode rekening vendor solar fiktif `Rp 1,4 Miliar`, lalu bergeser ke slip transfer lama milik **Aris Wijaya**. Tiba-tiba lampu lorong depan menyala dari balik kaca buram ruang arsip! Damar mematikan lampu mejanya dalam satu klik.
- **Kamera:** `preset_whip_pan` halus dari layar laptop menoleh cepat ke celah tirai kaca ruang arsip (`35 mm`) saat suara langkah sepatu terdengar!
- **Audio & Subtitel:**
  - **`L06` · Narator** *(instruct: `"Suara narator pria tegang terukur, sedikit berbisik di akhir"`)*
    - `tts_text`: `"Pinjaman solar satu koma empat miliar atas nama garasi itu dicairkan ke rekening penampung. Dan rekening itu ternyata terdaftar atas nama Om Aris sendiri."`
    - `sub_id`: `Kredit solar [Rp 1,4 miliar] garasi itu dicairkan / ke rekening penampung milik [Om Aris] sendiri.`
    - `sub_en`: *The garage's 1.4-billion fuel credit was funneled into a shell account registered to Uncle Aris himself.*
    - `pause_after_sec`: `0.30` *(SFX: `DOOR_UNLOCK_HEAVY` + langkah sepatu basah)*
  - **`L07` · Narator** *(instruct: `"Suara narator pria rendah menahan napas"`)*
    - `tts_text`: `"Tepat saat itu, pintu kantor depan terbuka. Damar langsung mematikan lampu ruang arsip."`
    - `sub_id`: `Pintu kantor depan [terbuka]. / Damar mematikan lampu ruang arsip.`
    - `sub_en`: *Just then, the front office door opened. Damar killed his desk lamp.*
    - `pause_after_sec`: `0.25`

### SHOT 05 (`00:34.0 – 00:46.5` · `Ketegangan Celah Tirai & Suara Om Aris`)
- **Micro-Header Atas:** `SUARA DI DEPAN`
- **Visual (*Aturan Ketegangan Brewer & Lichtenstein*):** Kamera mengintip dari balik *foreground* rak map besi di dalam ruang arsip yang gelap ke arah ruang kantor depan yang terang kuning hangat. **Om Aris** berdiri membelakangi kaca sambil meletakkan map sita di meja. Di hadapannya berdiri **satu sosok pria lagi** yang masih tertutup pilar pintu!
- **Kamera:** `preset_parallax_truck` sangat pelan (`58 mm`, geser kiri `12 cm` membuka celah pandang di balik rak arsip).
- **Audio & Subtitel (Dialog Subteks):**
  - **`L08` · Om Aris** *(instruct: `"Suara pria paruh baya santai, licik, meremehkan sambil terkekeh pelan"`)*
    - `tts_text`: `"Tenang saja. Damar itu cuma tukang ketik pajak. Mana ngerti dia urusan akta pengalihan."`
    - `sub_id`: `"Tenang saja. Damar itu cuma [tukang ketik]. / Mana ngerti dia urusan akta."`
    - `sub_en`: *"Relax. Damar is just a tax clerk. What does he know about transfer deeds?"*
    - `pause_after_sec`: `0.20`
  - **`L09` · Om Aris** *(instruct: `"Suara pria paruh baya dingin dan menekan"`)*
    - `tts_text`: `"Besok pagi kita gertak pakai surat sita rumah ibunya. Jumat malam pasti langsung tanda tangan."`
    - `sub_id`: `"Besok kita gertak pakai [rumah ibunya]. / Jumat malam pasti tanda tangan."`
    - `sub_en`: *"Tomorrow we threaten his mother's house. By Friday night, he'll sign."*
    - `pause_after_sec`: `0.35` *(VACUUM SILENCE DROP #1: musik berhenti 0,35 detik!)*

### SHOT 06 (`00:46.5 – 00:57.5` · `Twist Pengkhianat Kedua Terlihat di Kaca!`)
- **Micro-Header Atas:** `ORANG KEDUA`
- **Visual:** Sosok kedua melangkah maju mengambil gelas air di bawah lampu. Wajahnya tersorot penuh: **BAGAS** — memakai polo biru operasional garasi! Potong ke *extreme close-up* mata Damar di balik kacamata yang membelalak tipis tanpa suara, rahangnya mengeras.
- **Kamera:** `preset_snap_crash_zoom` (`40 mm → 80 mm` ke wajah Bagas, `impact_frames=[(f_reveal, 0.7)]`, lalu potong ke `75 mm` wajah Damar).
- **Audio & Subtitel:**
  - **`L10` · Narator** *(instruct: `"Suara narator pria menghantam pelan, penuh empati dingin"`)*
    - `tts_text`: `"Laki-laki kedua itu melangkah ke bawah lampu. Damar kenal betul wajahnya."`
    - `sub_id`: `Laki-laki kedua itu melangkah ke lampu. / Damar [kenal betul] wajahnya.`
    - `sub_en`: *The second man stepped under the light. Damar knew his face well.*
    - `pause_after_sec`: `0.25`
  - **`L11` · Narator** *(instruct: `"Suara narator pria getir namun terkendali"`)*
    - `tts_text`: `"Itu Bagas, sepupu yang paling keras menangis sambil memeluk bahu Damar di pemakaman ayahnya."`
    - `sub_id`: `Itu [Bagas]. Sepupu yang memeluk bahunya / paling erat di [pemakaman ayahnya].`
    - `sub_en`: *It was Bagas—the cousin who hugged him hardest at his father's funeral.*
    - `pause_after_sec`: `0.25`
  - **`L12` · Bagas** *(instruct: `"Suara pria muda akrab namun licin dan pelan"`)*
    - `tts_text`: `"Si si tivi depan sudah beres sejak bulan lalu, Yah. Besok pagi biar Bagas yang bujuk Damar pelan-pelan."`
    - `sub_id`: `"[CCTV depan] sudah beres sejak bulan lalu, Yah. / Besok biar Bagas yang bujuk Damar."`
    - `sub_en`: *"The front CCTV's been wiped since last month, Dad. I'll soften Damar up tomorrow."*
    - `pause_after_sec`: `0.35`

### SHOT 07 (`00:57.5 – 01:06.5` · `Tangan di Gagang Pintu & Aturan Profesi`)
- **Micro-Header Atas:** `SATU DORONGAN`
- **Visual:** *Close-up* tangan kanan Damar sudah menggenggam gagang pintu besi ruang arsip (`Y ≈ 960 px`). Buku jarinya memutih. Satu dorongan, mereka tertangkap basah. **TETAPI** mata Damar melirik ke meja depan tempat **printer kantor** & draf **Akta CV** diletakkan Om Aris (`Y ≈ 920 px`). Perlahan jari Damar melepaskan gagang pintu tanpa bunyi!
- **Kamera:** `preset_deadpan_breathing` (`55 mm`, *slow push-in* `12 cm` sangat tenang, `handheld = 0.55`).
- **Audio & Subtitel:**
  - **`L13` · Narator** *(instruct: `"Suara narator pria tegang menahan ledakan"`)*
    - `tts_text`: `"Tangan Damar sudah di gagang pintu. Satu dorongan saja, sandiwara mereka selesai malam itu."`
    - `sub_id`: `Tangannya sudah di [gagang pintu]. / Satu dorongan, sandiwara mereka selesai.`
    - `sub_en`: *His hand was on the handle. One push, and their act would end right there.*
    - `pause_after_sec`: `0.35` *(VACUUM SILENCE DROP #2: hening total 0,35 detik!)*
  - **`L14` · Narator** *(instruct: `"Suara narator pria dingin, tajam, penuh wibawa"`)*
    - `tts_text`: `"Tapi Damar mengurus pajak dan akta badan usaha sejak kuliah. Dan sejak dulu, dia cuma pegang satu prinsip."`
    - `sub_id`: `Tapi Damar mengurus [pajak dan akta] sejak kuliah. / Sejak dulu dia cuma pegang [satu prinsip].`
    - `sub_en`: *But Damar had handled tax and corporate deeds since college. He lived by one principle.*
    - `pause_after_sec`: `0.25`

### SHOT 08 (`01:06.5 – 01:14.0` · `Kalimat Ikonik & Cliffhanger Part 1`)
- **Micro-Header Atas:** `ATURAN PERTAMA` → `BERSAMBUNG`
- **Visual:** Damar mengangkat ponselnya di balik gelap kaca, memotret layar **e-Faktur** & draf akta CV di meja tanpa *flash*. Cahaya layar laptop memantul dingin di kacamatanya. Detik `01:11.5` layar meredup gelap elegan dengan kartu teks: **`BERSAMBUNG — Apa jebakan di halaman keempat akta CV itu?`**
- **Kamera:** `preset_deadpan_breathing` (`65 mm` *close-up* wajah Damar setengah bayangan *chiaroscuro*, *push-in* `10 cm`).
- **Audio & Subtitel:**
  - **`L15` · Damar (Monolog Batin / Suara Rendah)** *(instruct: `"Suara pria muda sangat tenang, rendah, dingin, penuh kepastian"`)*
    - `tts_text`: `"Jangan pernah menghentikan orang serakah yang sedang buru-buru tanda tangan."`
    - `sub_id`: `"Jangan pernah menghentikan [orang serakah] / yang sedang buru-buru [tanda tangan]."`
    - `sub_en`: *"Never interrupt a greedy man who is in a hurry to sign."*
    - `pause_after_sec`: `0.40` *(SFX: `SUB_BASS_THUD` dalam namun elegan)*
  - **`L16` · Narator** *(instruct: `"Suara narator pria menggantung penuh teka-teki"`)*
    - `tts_text`: `"Besok pagi Bagas datang membawa sarapan. Dan Damar sudah menyiapkan umpan pertamanya."`
    - `sub_id`: `BERSAMBUNG — Besok pagi Bagas datang. / Apa [umpan pertama] yang disiapkan Damar?`
    - `sub_en`: *TO BE CONTINUED — Tomorrow Bagas arrives. What bait did Damar set?*
    - `pause_after_sec`: `0.50`

---

## Caption Siap Posting (Comment-Bait TikTok / Reels / Shorts)
> Belum 40 hari ayahnya meninggal, pamannya sendiri mau sita rumah ibunya — dibantu sepupu yang paling dia percaya.  
> Kalau kamu di posisi Damar malam itu: **langsung dobrak pintunya**, atau **diam dan siapkan jebakan akta hari Jumat**? Tulis di komentar 👇  
> Follow biar nggak ketinggalan **PART 2: Sarapan dari Pengkhianat**.  
> `#TandaTanganHariJumat #CeritaBersambung #Animasi3D #DramaKeluarga #KarmaInstan`
