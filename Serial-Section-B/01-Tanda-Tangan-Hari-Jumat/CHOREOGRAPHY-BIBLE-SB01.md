# CHOREOGRAPHY, BLOCKING & LIGHTING BIBLE — "TANDA TANGAN HARI JUMAT" (`SB01`)

**Berlaku untuk:** Seluruh koding Blender 5.3.1 Multi-Shot V5 (`Part 1` s/d `Part 10`) oleh GPT/Codex atau Claude.  
**Tujuan:** Menghilangkan 100% tebak-tebakan koordinat, mencegah *clipping* tangan/meja/pintu, menjaga kontinuitas ruangan lintas episode, dan mengunci sinkronisasi *Narator-First* (mulut vs kelopak mata vs NLA Action).

---

## 1. Kalibrasi Skala Nyata Rig Karakter (`Protagonist_A/B` — Terukur di Blender 5.3.1)

Semua angka tinggi meja, kursi, pintu, dan kamera WAJIB mengacu pada ukuran asli model `Rig_Medium` berikut:
- **Telapak kaki berdiri:** `Z = 0.00 m` · **Puncak kepala/rambut:** `Z = 2.33 m`
- **Tulang `hips`:** `Z = 0.41 m` · **Tulang `chest`:** `Z = 0.97 m` · **Tulang `head`:** `Z = 1.24 m`
- **Garis Mata (*Eyeline*) Berdiri (`Idle_A`):** **`Z = 1.62 m`**
- **Garis Mata (*Eyeline*) Duduk (`Sit_Chair_Idle`):** **`Z = 1.26 m`**
- **Tinggi Standar Bebas *Clipping*:**
  - Permukaan atas **Meja Kerja / Meja Makan:** **`Z = 0.74 m`** (tebal daun meja `0.04 m`; dudukan kursi `Z = 0.44 m`).
  - Posisi **Gagang Pintu:** **`Z = 1.00 m`** (pas di jangkauan tangan `Interact` / `Use_Item`).

### Aturan Kostum & Wajib Sembunyikan *Backpack*!
> **PERINGATAN KRITIS:** Model `Protagonist_A.glb` dan `Protagonist_B.glb` memiliki mesh bawaan `*_Backpack` (tas ransel gunung) dan `*_Cap` / `*_Glasses`. **WAJIB set `obj.hide_render = True` dan `obj.hide_viewport = True` sesuai tabel karakter di bawah ini!**

| Karakter | Sumber Rig / `.glb` | Mesh yang WAJIB `hide_render = True` | Warna Kostum Principled BSDF (SSS+AO Aktif) | Fitur Tambahan |
| :--- | :--- | :--- | :--- | :--- |
| **Damar (27)** | `Protagonist_A.glb` | `Protagonist_A_Backpack` | Kemeja abu-abu arang bersih `(0.26, 0.28, 0.31)`, celana gelap `(0.09, 0.10, 0.12)` | **Kacamata ON**, `attach_eyelids` + `attach_lipsync_mouth(profile="dedi")` |
| **Om Aris (49)** | `Protagonist_B.glb` | `Protagonist_B_Backpack`, `Protagonist_B_Cap` *(atau ganti rambut gelap rapi)* | Batik/jaket cokelat-marun tua mewah `(0.18, 0.08, 0.07)` + **gelang jam emas metalik** di pergelangan kiri `(0.85, 0.64, 0.18, metallic=0.9, rough=0.18)` | `attach_eyelids` + `attach_lipsync_mouth(profile="asep")` |
| **Bagas (28)** | `Protagonist_A.glb` *(instance ke-2)* | `Protagonist_A_Backpack`, `Protagonist_A_Glasses` | Kaos polo biru tua operasional `(0.08, 0.18, 0.36)`, celana khaki gelap `(0.20, 0.18, 0.14)` | `attach_lipsync_mouth(profile="dedi")` |
| **Pak Hendra (52)** | `Protagonist_A.glb` *(instance ke-3)* | `Protagonist_A_Backpack`, `Protagonist_A_Glasses` | *Wearpack* mekanik biru pudar `(0.16, 0.26, 0.34)` (`roughness=0.78`), rambut abu-abu uban `(0.42, 0.43, 0.45)` | `attach_eyelids` + `attach_lipsync_mouth` |
| **Bang Asep** *(Cameo P03)* | **`Studio/Master-Rigs/Master_Asep.blend`** (`link_master_character`) | Sudah tersembunyi otomatis di Master Rig | Kostum asli Asep V4 (100% konsisten *Shared Universe*!) | Lengkap `3D eyelids`, *gyatt*, Sandal Swallow 3D, `EsKopi.glb` |

---

## 2. Denah Panggung 3D Kanonik (`X, Y, Z` dalam Meter — Konsisten Lintas Episode!)

### SET A · Kantor Garasi & Ruang Arsip Kaca (`Part 1`, `Part 3`, `Part 6`)
Dinding partisi kaca buram berada tepat di **`Y = 0.00 m`** membagi ruangan menjadi **Zona Arsip Gelap (Selatan, `Y < 0`)** dan **Zona Kantor Utama Terang (Utara, `Y > 0`)**:

```text
                   UTARA (+Y) · RUANG KANTOR UTAMA (Lampu Gantung Amber 3100K)
      +-------------------------------------------------------------------+  Y = +4.20
      | [Jendela Hujan X=-2.4]                     [Pintu Depan X=+1.7]   |
      |                                                                   |
      |           +-----------------------------------+                   |
      |           |   MEJA DIREKTUR (0.0, +2.35, 0.74)|                   |
      |           |  [Map Akta X=-0.15] [PRINTER 3L]  | <-- Printer Chekhov #1 (+0.62, +2.35, 0.75)
      |           +-----------------------------------+                   |
      |                 (Om Aris)          (Bagas)                        |
======+=====================[KACA BURAM]=========[Pintu Arsip X=+0.85]====+  Y =  0.00 (Partisi)
      |  [Rak Map Besi FG]                        o <- Gagang (+0.72, -0.04, 1.00)
      |  (-0.55, -0.50)       +-----------------------+                   |
      |                       | MEJA ARSIP DAMAR      |                   |
      |                       | (0.0, -1.55, 0.74)    |                   |
      |                       | [Laptop e-Faktur]     | <-- Chekhov #2 (0.0, -1.48, 0.75)
      |                       +-----------------------+                   |
      |                            (Kursi Damar Y=-2.10)                  |
      +-------------------------------------------------------------------+  Y = -3.20
                   SELATAN (-Y) · RUANG ARSIP DAMAR (Gelap Dingin Teal 5200K)
```

- **Color & Lighting Script SET A (*Kontras Teal vs Amber*):**
  - **Ruang Arsip (`Y < 0`):** Saat `Sh03–Sh04` lampu meja kecil menyala lembut (`Area Light` `6 W`, `4600K`); mulai akhir `Sh04` (`L07`) lampu meja **MATI (`0 W`)**, menyisakan pendaran biru-sian layar laptop (`Emission` `(0.35, 0.72, 1.0)`, `Area Light` `1.8 W` tepat di depan wajah/kacamata Damar) + *rim light* bulan biru dari jendela samping (`6500K`, `8 W`) sehingga siluet Damar 100% terbaca tajam meski di ruang gelap!
  - **Ruang Kantor Utama (`Y > 0`):** Lampu gantung plafon kuning-amber hangat (`Point/Area` radius `0.45 m`, `55 W`, `3100K` di `(0.0, +2.20, 2.75)`) → menciptakan kontras sinematik tajam saat kamera mengintip dari ruang gelap Damar melewati rak arsip & kaca buram ke Om Aris dan Bagas!
  - **Luar Jendela (`X < -2.40`):** Bidang jalan `asphalt_02` dengan `wet_puddles=True` (`Studio/Alat/photoreal_eevee_mac.py`) + lampu jalan sodium oranye di kejauhan agar kaca jendela memantulkan suasana hujan malam Indonesia.

### SET B · Pos Kopi Belakang Pagar Bang Asep (`Part 3` Cameo)
- Pagar kawat pemisah garasi di `Y = +1.40 m`; dipan kayu Asep di `(0.0, 0.0, 0.45)` (memakai pose `Jomok_SideLounge` bebas *clipping* dari `rig_and_props_v3.py`); **Sandal Swallow 3D** disandarkan di rak kayu samping `(0.72, 0.12, 0.85)` (**wajib terproyeksi di `Y_screen < 1160 px`** di atas subtitel!); `EsKopi.glb` di meja kecil `(-0.55, -0.18, 0.54)`; tiang kayu lentera amber + HP tua *timelapse* di `(-0.90, +0.95, 1.65)`.
  - **Color & Lighting Script SET B:** Subuh biru-ungu dingin (`kiara_1_dawn` HDRI `strength = 0.42`) dipadu pendaran lampu lentera gantung kuning-amber hangat (`3000K`, `22 W` + kerucut *volumetric light* tipis) tepat di atas dipan kayu Asep.

### SET C · Flashback Makam Mini, Ruang Makan Rumah Ibu Damar & Kantor Notaris (`Part 2`)
- **SET E-Mini — Flashback Match-Cut Hari Pemakaman (`P02 Sh01` `00:00–00:02.8`):**
  - Tanah rumput gelap basah hujan (`forrest_ground_01`), nisan kayu **`ALM. WIRYO`** di `(0.0, +0.95, 0.0)` dengan taburan kelopak bunga merah-putih, pencahayaan mendung dingin (`6500K`).
  - **Blocking Match-Cut:** Damar berbaju hitam tertunduk; Bagas berbaju hitam di samping kirinya menepukkan tangan kanan ke bahu kiri Damar (`Z ≈ 1.16 m`). Tepat di detik `02.8` (`frame 68`), potong *match-cut* posisi bahu & tangan yang sama persis ke ruang makan terang pagi (`SET C1`), lalu kamera bergerak turun melihat layar HP Bagas di kolong meja!
- **SET C1 — Ruang Makan Kecil Rumah Ibu Damar (`P02 Sh01b–Sh03`):**
  - Dinding plester krem pudar (`painted_plaster_wall`), lantai keramik/beton bersih.
  - **Meja Makan Kayu (`wood_cabinet_worn_long`):** pusat di `(0.0, 0.0, 0.0)`, permukaan atas **`Z = 0.74 m`** (ukuran `1.20 × 0.80 m`), **tanpa taplak penutup samping** agar kolong meja terbuka untuk kamera `Sh01` & `Sh03` yang mengintip layar HP Bagas di bawah meja (`Z = 0.58 m`)!
  - Posisi duduk berhadapan: **Damar** di `(0.0, -0.68, 0.0)` menghadap `+Y` (`rot_z = 0°`), **Bagas** di `(0.0, +0.68, 0.0)` menghadap `-Y` (`rot_z = 180°`). Properti mangkuk bubur & cangkir kopi di `(0.0, 0.0, 0.75)`.
  - **Lighting:** Cahaya matahari pagi miring dari jendela kiri (`X = -1.90 m`, `Sun/Area` `5200K`, *soft shadow*) + kontras layar HP Bagas menyala putih-biru di kolong meja yang teduh.
- **SET C2 — Ruang Kantor Notaris (`P02 Sh04–Sh05`):**
  - Meja kayu besar gelap `(0.0, 0.0, 0.74)`, rak buku hukum di latar `Y = +1.80 m`.
  - **Properti Chekhov #5 (`Dua Map`):** **Map Biru** `(-0.22, -0.10, 0.75)` dan **Map Merah Bata Tebal** `(+0.22, -0.10, 0.75)` terproyeksi jelas di **`Y_screen ≈ 920 px`** (aman di atas subtitel!).
  - **Damar** duduk di `(0.0, -0.75, 0.0)` (`rot_z = 0°`); siluet bahu Notaris (*foreground* OTS) di `(+0.35, +0.72, 0.0)` (`rot_z = 180°`).

### SET D · Bengkel Sewaan Pak Hendra (`Part 2 Sh06–Sh08` & `Part 4 Sh05–Sh08`)
- Lantai beton aus bernoda oli (`concrete_floor_worn_001` dengan `wet_puddles=True` di dekat pintu terbuka `Y = -2.80 m`), dinding seng/besi berkarat (`rust_coarse_01`).
- **Meja Kerja Besi Mekanik:** di `(0.0, +0.85, 0.0)` (tinggi `0.82 m`), di atasnya kotak kunci inggris merah & kain lap oli.
- **Pak Hendra** berdiri di `(-0.30, +0.35, 0.0)` menghadap pintu/Damar (`rot_z = 165°`); **Damar** berdiri di `(+0.28, -0.65, 0.0)` menghadap Pak Hendra (`rot_z = -15°`).
- **Color & Lighting Script SET D:** Lampu tabung neon bengkel putih-kehijauan dingin di plafon (`4900K`, `35 W`) beradu dengan cahaya senja/malam hujan oranye jalanan dari mulut pintu garasi yang terbuka (`Y < -2.80 m`).

### SET E · Pemakaman Hijau Berkabut Senin Pagi (`Part 4 Sh01–Sh02`)
- Tanah rumput basah (`forrest_ground_01` + sebaran model CC0 `grass_medium_01`, `fern_02`, dan `tree_small_02` di latar `Y = +3.5..+7.0 m`), langit fajar pucat berkabut (`kiara_1_dawn` HDRI `strength = 0.85`).
- **Makam & Nisan Kayu Pak Wiryo:** di `(0.0, +1.20, 0.0)` (tinggi nisan `0.62 m`).
- **Blocking Twist Kamera (`P04 Sh01`):**
  - **Om Aris** berlutut (`Sit_Floor_Idle` + kepala menunduk) di `(0.0, +0.45, 0.0)` menghadap nisan (`rot_z = 0°`).
  - **Bagas** berdiri di `(+0.68, -1.35, 0.0)` (`rot_z = 18°`) memegang ponsel vertikal setinggi dada (`(+0.52, -1.05, 1.28)`) merekam akting menangis ayahnya!
  - Kamera mulai *tight* pada Om Aris `(0.15, -0.45, 1.05)`, lalu *pull-back truck* mundur ke `(+0.95, -2.05, 1.38)` sehingga bahu & layar HP Bagas masuk ke *foreground* kanan!

---

## 3. Kontrak Akting Animator, Kelopak Mata & *Lip-Sync* (`Narator-First` Rules!)

1. **ATURAN MUTLAK ANTI-2-BIBIR BERTUMPUK & MULUT DIAM SAAT NARATOR BICARA (`ZERO DOUBLE-LIP BUG`):**
   - **Akar Bug yang DILARANG KERAS:** Mesh kepala asli KayKit (`Protagonist_A.glb` / `Protagonist_B.glb`) **sudah memiliki pahatan (sculpture) lekuk bibir asli**. Jika `attach_lipsync_mouth` dipasang lalu saat tokoh diam hanya dipipihkan (`ctrl.scale = (0.92, 1, 0.05)`), akan muncul **pita abu-abu/putih mengkilap di atas bibir pahatan asli (bug 2 bibir bertumpuk)**!
   - **Aturan Wajib di Kode Blender (`sb01_core.py` & `sb01_set.py`):**
     1. Jika seorang tokoh **0% berbicara lewat mulut di sebuah Part** (mis. **Damar di Part 1**, karena `L15` adalah monolog batin!), **JANGAN pasang `attach_lipsync_mouth` sama sekali** (`c.ctrl = None`) — gunakan murni pahatan bibir asli KayKit yang bersih!
     2. Untuk tokoh yang berbicara di Part tersebut: saat sedang diam (`v <= 0.02`), **SELURUH objek anak mulut tempelan (`lip_ring`, `cavity`, `teeth`, `tongue`) WAJIB `hide_render = True`** (di-*bake* ke `hide_render`) sehingga wajah kembali 100% bersih ke bibir pahatan asli!
     3. Saat tokoh membuka mulut (`v > 0.02`): warnai material cincin bibir (`lip_ring`) mengikuti **warna kulit gelap natural tokoh (`skin_color * 0.65`, `roughness = 0.82`, `specular = 0.20` — DILARANG warna pink/putih pucat plastik!)**, batasi skala bukaan maksimum `v_clamped = min(v, 0.72)` agar natural *grounded thriller*, dan ratakan vertex lekuk bibir pahatan asli di belakangnya (`bmesh` smooth pada zona mulut lokal) agar tidak tampak bayangan bibir ganda!
   - **Aturan Pitch Anchor Suara Pria (`RULES-SUARA-VOXCPM2.md`):** Seluruh anchor `edge-tts` untuk tokoh pria dewasa/muda (`narator`, `damar`, `aris`, `bagas`, `hendra`) WAJIB memakai rentang `pitch` **`-12Hz` s/d `+6Hz`** (**DILARANG KERAS** memakai `pitch > +12Hz` seperti `+70Hz` karena akan menggeser suara pria menjadi melengking seperti perempuan/chipmunk!). Kata singkatan Inggris seperti `CCTV` di `tts_text` wajib ditulis fonetik `"si si tivi"` (sementara `sub_id` tetap `[CCTV]`).
   - Pada seluruh baris `Narator` (`L01–L07`, `L10–L11`, `L13–L14`, `L16`), **mulut Damar, Om Aris, dan Bagas WAJIB tertutup (`v = 0` → `hide_render = True`)**!
   - Khusus **`L15` (*"Jangan pernah menghentikan orang serakah..."*)**: itu adalah **Monolog Batin Damar** saat bersembunyi hanya 2 meter di balik pintu kaca dari Om Aris & Bagas! Jadi **bibir Damar WAJIB TETAP TERTUTUP RAPAT** (tanpa rig mulut tempelan!), sedangkan aktingnya dimainkan lewat **kelopak mata yang menyipit dingin `(0.82 → 0.56)` + kilau layar laptop di kacamatanya**!
   - Di Part 1, mulut 3D HANYA bergerak pada:
     - **`L08` & `L09`:** `Om Aris` berbicara (`mouth_lipsync_char = "aris"`).
     - **`L12`:** `Bagas` berbicara (`mouth_lipsync_char = "bagas"`).
   - **Di Part 2 (`Naskah-P02.md`):** Mulut HANYA bergerak pada **`L02` (`bagas`)**, **`L04` (`damar` — ekspresi lesu akting `(0.52, 0.52)`)**, **`L08` (`damar` — tajam dingin `(0.76, 0.76)`)**, serta **`L10` & `L11` (`hendra`)**. Seluruh baris Narator (`L01, L03, L05, L06, L07, L09, L12`) mulut wajib tertutup!
   - **Di Part 3 (`Naskah-P03.md` — Cameo Asep):**
     - **`L02` (`asep`):** Bang Asep masih rebahan `Jomok_SideLounge`, **kelopak kiri melek `(1.0, 0.0)`** sementara kanan tetap merem, mulut Asep *lip-sync* santai!
     - **`L03` (`asep`):** Kelopak Asep *half-lidded* `(0.62, 0.62)` mengulurkan kartu MicroSD kecil, lalu kembali merem `(0.0, 0.0)` di `L04`.
     - **`L05` & `L07` (`aris`)**, **`L06` (`damar`)** di SET A Kantor Garasi; baris Narator (`L01, L04, L08–L12`) mulut tertutup!
   - **Di Part 4 (`Naskah-P04.md`):** Mulut HANYA bergerak pada **`L02` (`aris` di makam/layar HP)**, **`L06` (`hendra` marah membanting lap oli — `impact_frames`)**, serta **`L07` & `L09` (`damar` menahan pergelangan tangan Pak Hendra dengan tenang)**. Seluruh baris Narator (`L01, L03, L04, L05, L08, L10`) mulut tertutup!

2. **Pustaka NLA Action Terverifikasi (Dari 40 Action `mixamo_nla_helper.py`):**
   - Duduk mengetik / tanda tangan di meja: **`Sit_Chair_Idle`** (tumpuk *additive/override* ringan `Use_Item` saat tangan mendorong map / mengetik).
   - Berdiri tenang mengintip / mendengar: **`Idle_A`** (`scale = 0.75` agar napas tenang dan tidak goyang berlebihan).
   - Berbicara angkuh di meja depan (Om Aris): **`Idle_B`** → **`Interact`** saat meletakkan map sita.
   - Melangkah masuk ke bawah lampu (`Sh06` reveal Bagas): **`Walking_A`** (`frames 1117–1165`) *blend* `8 frame` ke **`Idle_A`** (`frames 1166–1380`).
   - Memegang lalu melepas gagang pintu (`Sh07` Damar): **`Interact`** dimainkan `0.0 → 0.55` (tangan menggenggam gagang pada `(0.72, -0.04, 1.00)`), tahan, lalu mundur halus kembali ke **`Idle_A`** (melepas gagang tanpa suara).

3. **Koreografi Kelopak Mata Damar (`set_eyelids(lids, L, R)`):**
   - `Sh01–Sh02` (Flash-forward tenang): `(0.72, 0.72)` → menyipit tipis penuh kendali `(0.58, 0.58)` saat Om Aris tanda tangan.
   - `Sh03–Sh04` (Fokus baca e-Faktur): `(0.80, 0.80)` + 1 kedipan natural (`0.05` selama 3 frame di tengah shot!).
   - `Sh06` (Melihat wajah Bagas di bawah lampu!): **membuka lebar kaget `(1.00, 1.00)`** tepat saat wajah Bagas tersorot (`f=1155`), tahan 16 frame, lalu menyipit dingin kecewa `(0.62, 0.62)`.
   - `Sh07–Sh08` (Melepas gagang & memotret bukti): `(0.56, 0.56)` (*cold auditor gaze*).

---

## 4. Aturan Visual Zona Aman Layar Vertikal `1080 × 1920`
- **`Y = 140 – 250 px`:** Kapsul **Micro-Header Atas** (`BELUM 40 HARI`, `<< MUNDUR 48 JAM`, `REKENING SIAPA?`, `ORANG KEDUA`, dst.).
- **`Y = 260 – 1220 px`:** **ZONA AKSI UTAMA & SEMUA PROPERTI CHEKHOV** (wajah karakter, layar laptop `Rp 1,4 Miliar`, printer 3 lembar, map akta, gagang pintu — **100% wajib di area ini!**).
- **`Y = 1280 – 1640 px`:** **ZONA SUBTITEL DWIBAHASA** (Baris 1–2 Bahasa Indonesia `Georgia Bold` putih + kata `[...]` kuning emas `#FFD646`; Baris 3 Bahasa Inggris `Georgia Italic` ukuran 62% putih keabuan `#DCE4F0`).
- **`X = 920 – 1080 px` (Tepi Kanan Bawah):** Kosongkan dari objek penting (tertutup tombol Like/Komen/Share TikTok & Reels).
