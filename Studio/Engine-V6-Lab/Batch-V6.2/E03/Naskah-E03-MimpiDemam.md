# NASKAH PRODUKSI · BANG ASEP V5 (JAMET COOL): "MIMPI DEMAM JAM TIGA SORE"

**Section Studio:** Section A — Komedi Absurd *Fever-Dream* + *Aura Farming* (`1 Episode Tuntas + Seamless Loop`)  
**Status:** **APPROVED OLEH PRODUCER — SIAP PRODUKSI PENUH (WORKFLOW V5)**  
**Target Durasi:** `52,0 detik` (`1.248 frame @ 24 fps`, **8 Shot Multi-Shot V5**: `Sh01..Sh08`)  
**Musik Utama:** `Studio/Assets-Music/true_aura_super_slowed_in_this_town.wav` (*Bass Drop* meledak tepat di `Shot 06` saat Asep menaikkan kacamata cengdem!)

---

## Redesain Karakter Resmi: `ASEP V5 — JAMET COOL AURA FARMER`
1. **Rambut:** *Comma hair* hitam belah tengah bervolume (dua lengkung poni melengkung keren di dahi).
2. **Kacamata:** **Kacamata hitam *cengdem* tipis persegi panjang**, dipasang agak turun di batang hidung (mata setengah ngantuknya mengintip sedikit di atas bingkai; di `Shot 05` didorong naik pakai 1 jari telunjuk!).
3. **Aksesori Wajib:**
   - **Kalung rantai perak tipis** (`metallic = 0.95, roughness = 0.15`) di leher kaos/kemeja terbuka.
   - **HP kentang layar retak diikat 2 karet gelang kuning** bekas bungkus nasi uduk.
   - Celana pendek santai + **Sandal Jepit Swallow** biru-putih (*kontras jamet tongkrongan tapi kamera memperlakukannya seperti mafia miliarder*).
   - *Detail Easter Egg di `Shot 08`:* Plester kompres demam kecil (`39,4°C`) mengintip tipis di balik poni *comma hair*-nya.
4. **Aturan Rigging & Suara:**
   - **Zero Double-Lip Bug:** Saat `v <= 0.025`, seluruh mesh anak mulut animasi WAJIB `hide_render = True` (ter-*bake*). Warna bibir `skin_color * 0.64` (`roughness = 0.82`).
   - **Gaya Suara Asep:** Rendah, kalem, santai tongkrongan, `0%` panik, berbicara sok filosofis dalam padahal kalimatnya `0%` masuk akal.

---

## Peta 8 Shot & Dialog Lengkap (`L01–L11` · *Versi Kosakata Tongkrongan +62 & Pattern-Interrupt*)

> **Trik Pro FYP TikTok/Reels:** Di `tts_text` (suara), kata celetukan seperti `"bangsat"` dan `"anjing"` diucapkan utuh natural manusia supaya efek kaget-lucunya pecah. Di `sub_id` (teks layar), ditulis `[b*ngsat]` dan `[anj*ng]` supaya lolos 100% sensor OCR TikTok/IG tanpa risiko *shadowban*!

### SHOT 01 (`00:00 – 00:07.2` · `Hook Pattern-Interrupt: Tanah Segala Nelpon`)
- **Micro-Header Atas:** `JAM 15.04 WIB`
- **Visual:** Halaman kosan sore mendung ungu-oranye super sinematik sehabis hujan (`BLENDER_EEVEE` Raytracing, genangan aspal memantulkan langit). **Asep Jamet Cool** duduk bersandar miring satu kaki di dipan, kacamata cengdem turun di hidung, jari memutar HP karet gelang. Tiba-tiba **tanah aspal di bawah kakinya berdering**, retak lembut, dan menyodorkan gagang telepon kabel merah dari dalam tanah! Asep menempelkan HP karet gelangnya ke gagang telepon tanah itu dengan muka malas.
- **Kamera:** `preset_parallax_truck` rendah sinematik (`35 mm`, DOF `f/2.6`).
- **Audio & Subtitel:**
  - **`L01` · Bang Asep** *(instruct: `"Suara pria muda Jakarta malas ngantuk agak serak menggerutu datar tapi santai"`)*
    - `tts_text`: `"Apaan lagi dah, bangsat. Jam tiga sore tanah segala nelpon."`
    - `sub_id`: `"Apaan lagi dah, [b*ngsat]. / Jam tiga sore [tanah segala nelpon]."`
    - `sub_en`: *"What now, damn it. Three in the afternoon and the literal ground is calling me."*
    - `pause_after_sec`: `0.12`
  - **`L02` · Suara Tanah** *(instruct: `"Suara pria bapak-bapak panik gemetar hampir menangis lewat sambungan telepon"`)*
    - `tts_text`: `"Sep, tolongin gue Sep! Bapak gue barusan kena air, sekarang dia becek nggak bisa bangun!"`
    - `sub_id`: `"Tolongin gue, Sep! Bapak gue barusan [kena air], / sekarang dia becek nggak bisa bangun!"`
    - `sub_en`: *"Help me Asep! My dad just got hit by water—now he's muddy and can't get up!"*
    - `pause_after_sec`: `0.18`

### SHOT 02 (`00:07.2 – 00:14.2` · `Head Fake #1: Hujannya Pilih Kasih Kena Sepeda`)
- **Micro-Header Atas:** `HUJAN PILIH KASIH`
- **Visual:** **Dedi** berlari panik membawa ember kosong, **TETAPI** satu gumpal awan mendung kecil ukuran `1 meter` justru berhenti dan menurunkan hujan deras **hanya tepat di atas satu sepeda parkir**! Stang sepedanya menggigil meriang sambil diselimuti sarung kotak-kotak!
- **Kamera:** `preset_whip_pan` dari telepon tanah ke sepeda yang kehujanan sendiri (`38 mm`).
- **Audio & Subtitel:**
  - **`L03` · Dedi** *(instruct: `"Suara pria muda Jakarta panik heboh melapor kejadian aneh"`)*
    - `tts_text`: `"Anjir Sep, hujannya malah milih sepeda doang! Sekarang sepedanya meriang minta dikerokin pake koin gopek!"`
    - `sub_id`: `"Anjir Sep, hujannya malah [milih sepeda doang]! / Sepedanya meriang minta dikerokin!"`
    - `sub_en`: *"Bro, the rain singled out the bike! Now it's got the chills begging for a coin scrape!"*
    - `pause_after_sec`: `0.15`
  - **`L04` · Narator** *(instruct: `"Suara narator thriller sangat serius berat seolah ini bencana nasional"`)*
    - `tts_text`: `"Masalahnya makin runyam, karena standar sepedanya belum makan nasi dari kemarin."`
    - `sub_id`: `Masalahnya makin runyam. Standar sepedanya / [belum makan nasi] dari kemarin.`
    - `sub_en`: *Matters grew dire—the bike's kickstand hadn't had rice since yesterday.*
    - `pause_after_sec`: `0.20`

### SHOT 03 (`00:14.2 – 00:21.0` · `Head Fake #2: Angin Tetap Bahagia Walau Ditolak Pinjol`)
- **Micro-Header Atas:** `ANGIN TETAP BAHAGIA`
- **Visual:** Potong kontras ke *slow-motion* indah penuh cahaya senja keemasan: di tengah kekacauan tanah becek dan sepeda menggigil di belakang, sebuah **Kipas Angin Berdiri** (dengan kacamata hitam kecil & pita senyum damai) berputar anggun meniup kelopak bunga dengan penuh ketenangan jiwa!
- **Kamera:** `preset_deadpan_breathing` (`52 mm`, *push-in* puitis ala iklan parfum mahal).
- **Audio & Subtitel:**
  - **`L05` · Narator** *(instruct: `"Suara narator pria hangat filosofis penuh rasa haru seperti film peraih piala"`)*
    - `tts_text`: `"Walaupun begitu, angin tetap memilih bahagia selalu. Padahal dia baru aja ketolak pinjol gara-gara KTP-nya kebawa terbang."`
    - `sub_id`: `Walaupun begitu, [angin tetap bahagia] selalu. / Padahal baru ketolak [pinjol] gara-gara KTP-nya terbang.`
    - `sub_en`: *Even so, the wind stayed happy forever—despite getting rejected for a loan after its ID blew away.*
    - `pause_after_sec`: `0.22`

### SHOT 04 (`00:21.0 – 00:27.4` · `Puncak Krisis Logika Demam`)
- **Micro-Header Atas:** `JUMAT TARUH MANA?`
- **Visual:** Galon air kosong tiba-tiba menggelinding dramatis menabrak ember Dedi dalam *slow-motion*. Dedi berlutut memegang kepalanya di atas aspal basah, menoleh ke arah Asep sebagai harapan terakhir umat manusia!
- **Kamera:** `preset_epic_low_angle` (`30 mm`, `dutch_deg = -5.0`).
- **Audio & Subtitel:**
  - **`L06` · Dedi** *(instruct: `"Suara pria muda putus asa berteriak dramatis penuh emosi"`)*
    - `tts_text`: `"Buset Sep, tanahnya makin tantrum! Kalau hari ini Kamis, besok Jumatnya mau ditaruh di mana, kocak?!"`
    - `sub_id`: `"Kalau hari ini Kamis, terus besok / [Jumatnya mau ditaruh di mana], kocak?!"`
    - `sub_en`: *"If today is Thursday, where the hell do we put Friday tomorrow?!"*
    - `pause_after_sec`: `0.40` *(VACUUM SILENCE DROP: musik & suara hujan berhenti total 0,40 detik!)*

### SHOT 05 (`00:27.4 – 00:34.0` · `Kacamata Cengdem Naik Satu Jari — Jamet Cool Mode`)
- **Micro-Header Atas:** `SANTAI DULU`
- **Visual:** *Extreme close-up* wajah **Asep Jamet Cool**. Belahan *comma hair*-nya bergoyang tipis ditiup angin. Kilau lampu jalan memantul di kalung rantai peraknya dan di karet gelang kuning HP-nya. Dengan **satu jari telunjuk**, Asep mendorong naik **kacamata hitam cengdem**-nya pelan-pelan sambil mengangkat dagu `4 derajat`!
- **Kamera:** `preset_snap_crash_zoom` (`38 mm → 72 mm` ke kacamata cengdem Asep).
- **Audio & Subtitel:**
  - **`L07` · Bang Asep** *(instruct: `"Suara pria muda rendah, kalem, cool jamet tongkrongan, datar tapi sok bijak banget"`)*
    - `tts_text`: `"Santai dulu nggak sih. Namanya juga air, kalau kering mah rengginang, bangsat."`
    - `sub_id`: `"Santai dulu nggak sih. Namanya juga air, / kalau kering mah [rengginang, b*ngsat]."`
    - `sub_en`: *"Chill out first, bro. Water is water—if it's dry it's a cracker, damn it."*
    - `pause_after_sec`: `0.25` *(SFX: `SUB_BASS_DROP_IMPACT` -> lagu `true_aura_super_slowed_in_this_town.wav` MELEDAK PENUH!)*

### SHOT 06 (`00:34.0 – 00:42.0` · `BASS DROP AURA FARMING — Ilmu Padi Tanpa Arti`)
- **Micro-Header Atas:** `MENYALA ABANGKU`
- **Visual:** **AURA FARMING MAKSIMAL!** Kamera *low-angle* mengitari Asep yang berjalan *slow-motion* dengan tangan kiri di saku celana pendek, kalung perak berkilau di bawah sorot *volumetric god-rays* ungu-emas! Sambil lewat tanpa menoleh, Asep menepuk pelan stang sepeda (awan hujan kecilnya langsung sungkem lalu menghilang!) dan menyentil gagang telepon tanah pakai ujung Sandal Swallow sampai tanahnya langsung kering mulus mengkilap!
- **Kamera:** `preset_epic_low_angle` + *parallax orbit* (`28 mm`, *motion blur* + partikel debu emas).
- **Audio & Subtitel:**
  - **`L08` · Bang Asep** *(instruct: `"Suara pria muda super cool, dalam, tenang berwibawa di atas dentuman musik"`)*
    - `tts_text`: `"Biarkan sepeda tetap ilmu padi. Karena kalau Jumat digeser ke Selasa, kasihan galon belum bayar kosan. Paham?"`
    - `sub_id`: `"Biarkan sepeda tetap [ilmu padi]. Kalau Jumat ke Selasa, / kasihan [galon belum bayar kosan]. Paham?"`
    - `sub_en`: *"Let the bicycle stay humble. Move Friday to Tuesday and the water jug can't pay rent. Got it?"*
    - `pause_after_sec`: `0.30`

### SHOT 07 (`00:42.0 – 00:47.8` · `Semua Terharu Tanpa Paham`)
- **Micro-Header Atas:** `KELAS BOS`
- **Visual:** Dentuman *slowed bass* masih menggema elegan. Dedi terpana dengan mata berkaca-kaca lalu bertepuk tangan pelan penuh rasa hormat. Sepeda berdiri tegak gagah tanpa sarung, Kipas Angin menunduk hormat, dan gagang telepon merah masuk kembali dengan tenang ke dalam aspal!
- **Kamera:** `preset_ots_reverse` dari balik bahu jamet keren Asep melihat Dedi yang terharu (`48 mm`).
- **Audio & Subtitel:**
  - **`L09` · Dedi** *(instruct: `"Suara pria muda berbisik takjub, terharu dan merinding kagum"`)*
    - `tts_text`: `"Anjing. Gue nggak ngerti maksudnya, tapi menyala banget kata-kata lo, Sep."`
    - `sub_id`: `"[Anj*ng]. Gue nggak ngerti maksudnya, / tapi [menyala banget] kata-kata lo, Sep."`
    - `sub_en`: *"Damn. I understood zero percent of that, yet your words are straight fire, Asep."*
    - `pause_after_sec`: `0.22`

### SHOT 08 (`00:47.8 – 00:52.5` · `Reveal Plester Demam 39,4°C & Seamless Loop`)
- **Micro-Header Atas:** `DEMAM 39,4°C`
- **Visual:** Asep duduk kembali di dipan **persis di posisi Frame 0 `Shot 01`**, menurunkan lagi kacamata cengdem ke ujung hidungnya. Saat poninya tersibak sedikit, terlihat ujung **plester kompres demam biru** menempel di dahinya! Detik `51.8`: aspal di bawah kakinya bergetar berdering lagi → **100% Seamless Loop menyambung ke Frame 0!**
- **Kamera:** `preset_deadpan_breathing` mengunci ke koordinat awal `Shot 01` (`35 mm`).
- **Audio & Subtitel:**
  - **`L10` · Narator** *(instruct: `"Suara narator pria datar dingin memberi peringatan serius"`)*
    - `tts_text`: `"Makanya jangan tidur jam tiga sore habis kehujanan. Apalagi perut belum kemasukan nasi."`
    - `sub_id`: `Jangan tidur [jam tiga sore] habis kehujanan. / Apalagi perut belum kemasukan nasi.`
    - `sub_en`: *That's why you never nap at 3 PM after the rain—especially without rice in your belly.*
    - `pause_after_sec`: `0.35`

---

## Caption Siap Posting
> Mimpi pas ketiduran jam 3 sore habis kehujanan be like 💀🔥  
> Siapa yang kalau panas dalam mimpinya nyambung kemana-mana tapi di dalem mimpi berasa masuk akal banget? 👇  
> `#BangAsep #AuraFarming #MimpiDemam #KomediAbsurd #Animasi3D #JametCool`
