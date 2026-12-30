# RULES · Visual 3D, Shader, Sinematografi & Naskah (`director-md/1.0`)

**Berlaku untuk:** Seluruh film & episode vertikal 9:16 di `Cerita-AI/` · **Status:** Aturan Wajib Produksi.

## 1. Gaya Karakter 3D Otentik (`Coastal / Studio Designer-Vinyl 3D`)
- **Dilarang Kepala Kotak / Kloning Channel Lain:** Semua karakter 3D memakai proporsi kolektibel **2,9–3,1 kepala** dengan kepala **oval-pir organik berpahat** (*verified outward-normal mesh*, pipi lembut, dagu membulat), hidung kancing, mata 3D mengilap dengan *dual catchlights*, alis 3D berartikulasi, rambut berpahat berlapis, dan tangan *mitten + thumb* dengan batas sendi anti-clipping.
- **Kontras Material PBR:** Kulit vinil satin-matte (`roughness 0.46–0.48`), kain katun/jaket matte (`roughness 0.88–0.90` dengan tekstur tenun), mata mengilap (`roughness 0.05`, `clearCoat 1.0`).
- **Setiap Film Punya Palet & Siluet Unik:** Dilarang memakai ulang palet warna atau prop Pulau Lamat pada film bergenre lain.

## 2. Aturan Shader, Warna & Occlusion (Bebas Kuning Pekat!)
Temuan kritis dari QC visual V3 → V4:
1. **Dilarang Tumpuk Cahaya Kuning (`Yellow-Sepia Stacking`):** Jangan menggabungkan kulit hangat + lampu key kuning + rim oranye + bounce kuning sekaligus.
2. **Pencahayaan Siang Netral (`5600K`) + IBL Wajib:**
   - Setiap adegan WAJIB memasang `scene.lightingEnvironment.contents` (peta lingkungan IBL equirectangular netral siang vs dingin malam/indoor) agar refleksi PBR hidup dan alami.
   - Cahaya siang memakai `key` putih matahari bersih (`1.00, 0.98, 0.94`) + `fill` biru langit lembut (`0.78, 0.89, 0.98`) agar kulit tampak segar dan enak dilihat mata.
3. **Real Occlusion Wajib:**
   - Aktifkan **Hardware Metal SSAO** pada `SCNCamera` (`screenSpaceAmbientOcclusionIntensity = 1.35–1.50`, `radius = 0.12`, `bias = 0.014`) + *baked soft AO* di bawah dagu & garis rambut agar setiap lekukan (leher, kerah, jari, meja) punya kedalaman nyata.
   - Gunakan **bayangan berwarna** (biru-abu/slate dingin, **dilarang hitam pekat `#000000`**) dan `shadowBias >= 0.025` untuk mencegah artefak garis bayangan di wajah.
   - Aktifkan `wantsHDR = true` (`wantsExposureAdaptation = false`) agar tidak pernah *blown-out* putih.

## 3. Sinematografi Vertikal 9:16 & Disiplin Nada
- **Z-Axis Depth Staging:** Selalu susun kedalaman *Foreground (bokeh) → Midground (subjek utama) → Background* dengan `wantsDepthOfField = true`.
- **Tata Bahasa Kamera:** L→R untuk keakraban/gerak alami; R→L untuk hambatan/konflik; *High Angle* (5–10°) untuk kerentanan; *Low Angle* (5–10°) untuk dominasi/kesombongan; **Hitchcock Dolly Zoom** ($f(t) = f_0 \cdot d(t)/d_0$) untuk puncak guncangan emosi.
- **Pergeseran Mood Minimal Δ1,200K:** Perubahan suasana emosi (komedi/hangat → konflik/patah hati/horor) harus terbaca seketika lewat rasio **Key:Fill (`2.5:1 → 7:1`)** dan suhu warna.
- **Disiplin Efek:** Stiker/efek komik ringan hanya boleh dipakai pada genre komedi murni; **dilarang keras** menempelkan efek slapstick (`💧`, `O O`, `💔`, *speed-lines*) di atas momen drama serius.

## 4. Standar Naskah Eksekusi (`director-md/1.0`) & Kurva Double-Hook
- **Hook Pembuka Relate (0–4 dtk):** Utamakan **monolog batin sudut pandang pertama** (*internal dialogue*) atau kontradiksi visual/bukti konkret yang langsung *relate* — dilarang pembuka ceramah (*"Bayangin!"*) atau *lore dump* membingungkan.
- **Kurva 6 Beat Wajib (32–45 dtk):** `HOOK` → `SETUP / WARMTH / CONVO` → `ESCALATION` → `CLIMAX` → **`PEREDAAN`** (jeda napas/awkward/nyesek agar emosi meresap) → **`RE-HOOK`** (grafik naik lagi lewat petunjuk visual / cliffhanger Ep 2).
- **Tes 0% Volume (Wajib Lulus):** Seluruh konflik harus terbaca meski suara dimatikan, dengan subtitel 1–2 baris pendek di zona aman TikTok (`Y: 64–76%`, `X: 8–84%`) tanpa tertindih tombol kanan atau caption bawah.
- **Pratinjau 10 Keyframe Wajib:** Sebelum render MP4 penuh, wajib render & inspeksi visual `contact_sheet.png` dulu.

---

## 5. STANDAR WAJIB 12 PILAR SINEMA BLENDER 5.3.1 (DARI GAME KE FILM)
**Target Engine:** Blender 5.3.1 (`BLENDER_EEVEE` · Apple Silicon Metal GPU) · **Modul Referensi:** `Aura-Video/V3-Bible/cinema_12pillars_v4.py`.
Setiap adegan Blender 3D produksi WAJIB memenuhi seluruh **12 Pilar Sinema** berikut agar hasil akhir tampil sebagai film sinematik (*feature-film look*), bukan *viewport game* datar:

1. **Procedural Noise (Pecah Permukaan & Masker Organik):**
   - Gunakan `ShaderNodeTexNoise` (koordinat `Object` 3D/4D) untuk memecah pengulangan *tiling* PBR (mikro-tonal `Scale 14.0`, masker genangan air `Scale 1.85, Detail 5.5, Distortion 0.32`, awan badai & kabut energi).
2. **Normal Maps (Relief Mikro PBR 2K):**
   - Wajib pasang peta normal 2K (`Non-Color` → `ShaderNodeNormalMap`) pada beton, kayu, dan kain. Pada permukaan basah, turunkan `Normal Strength` dari `0.92` (beton lembap) ke `0.04` di dalam genangan agar meniskus air datar seperti cermin.
3. **Roughness Maps (Kontras Basah vs Kering):**
   - Dilarang memakai nilai *roughness* tunggal datar. Campurkan peta `rough.jpg` (`Non-Color`, *damp concrete* `0.64–0.86`, rerata `~0.78`) dengan masker genangan menuju `0.04` (*mirror-wet puddle*) + dorongan `Coat Weight 0.85` (`Coat Roughness 0.03`) dan penggelapan porositas basah (`MULTIPLY (0.50, 0.54, 0.62)`).
4. **Ambient Occlusion (Bayangan Kontak & Celah Nyata):**
   - Wajib suntikkan `ShaderNodeAmbientOcclusion` (`samples=4`, `only_local=False`, `Distance 0.22–0.45`) dikalikan (`ShaderNodeMix` `RGBA/MULTIPLY`) ke `Base Color` pada lantai, kayu/prop, dan karakter. Gunakan warna celah *cool slate* `(0.14–0.34, 0.16–0.35, 0.22–0.44)` — **dilarang hitam mati `#000000`**.
5. **HDRI Sky (IBL 2K + Dual-Path World):**
   - Wajib pasang HDRI 2K Poly Haven (`ShaderNodeTexEnvironment`) melalui jalur `ShaderNodeLightPath -> Is Camera Ray`: jalur IBL (`Strength 0.45–0.55`) untuk refleksi/pencahayaan PBR alami, dan jalur kamera untuk langit senja/kosmik bergradasi + awan prosedural.
6. **Soft Shadows (Penumbra Halus & EEVEE Shadow Quality):**
   - Semua lampu praktis & rim wajib memakai radius lembut (`POINT/SPOT shadow_soft_size >= 0.45`, `AREA size >= 1.8`) serta aktifkan `eevee.use_shadows = True`, `shadow_ray_count = 2`, `shadow_step_count = 8`, `shadow_resolution_scale = 1.0`.
7. **Planar Reflection (Refleksi Cermin Genangan Nyata):**
   - Aktifkan `scene.eevee.use_raytracing = True` dan letakkan probe planar nyata `bpy.data.lightprobes.new(..., type='PLANE')` di `z = +0.005 m` (`scale = (size*0.5, size*0.5, 1.0)`, `influence_distance = 8.0`, `clip_start = 0.02`) agar genangan memantulkan UFO, Black Hole, Titan, lentera, dan karakter secara akurat.
8. **Subsurface Scattering / SSS (Kulit Hidup Berpendar Hangat):**
   - Suntikkan SSS pada material kulit/karakter `Principled BSDF` (`Subsurface Weight = 0.25–0.26`, `Subsurface Radius = (1.0, 0.38, 0.20)`, `Subsurface Scale = 0.045`) sambil melewati material kaca/mata/logam (`Metallic > 0.55`) dan mempertahankan penuh tautan tekstur *albedo* GLB/KayKit (idempoten).
9. **Particles (Debu Senja, Bara Angin & Percikan Plasma):**
   - Tambahkan partikel atmosfer ringan ber-emisi (mesh gabungan poligon rendah dengan `visible_shadow = False`, radius halus `0.005–0.013 m`) untuk kedalaman udara tanpa beban *bake* fisika berat.
10. **Volumetric Light (Kerucut Cahaya / God-Ray Cepat Tanpa Blackout):**
    - Bangun *Volumetric Light Cone* dari kerucut terbuka *smooth-shaded* (`visible_shadow = False`, `surface_render_method = 'BLENDED'`) memakai **`ShaderNodeAddShader(Transparent BSDF, Emission)`** yang dikalikan 3 masker: (a) Fresnel *edge-fade* `(1 - Facing)^2.85`, (b) gradasi vertikal `B_SPLINE` (`0.0` di ujung bawah & `0.0` di ujung atas agar nol garis tepi), dan (c) kabut `4D Noise` teranimasi (`W`).
11. **Motion Blur (Kecepatan Sinematik Nyata):**
    - Aktifkan `scene.render.use_motion_blur = True`, `scene.render.motion_blur_shutter = 0.55`, `scene.eevee.motion_blur_steps = 2` untuk sapuan tangan, lemparan sandal berputar, efek terbang, dan *whip-pan*.
12. **Cinema Color Grade & Film Compositor (Blender 5.3.1 Verified):**
    - Wajib gunakan `CompositorNodeTree` (`scene.compositing_node_group`) + `NodeGroupOutput` (`ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")`) dengan rantai:
      1. `CompositorNodeGlare` (**Bloom**, `Quality='Medium'`, `Threshold=1.35`, `Strength=0.34`, `Size=0.58`)
      2. `CompositorNodeGlare` (**Anamorphic Streaks**, `Quality='Medium'`, `Threshold=5.5`, `Strength=0.30`, `Streaks=2`, `Fade=0.86`)
      3. `CompositorNodeLensdist` (`Distortion=-0.006`, `Dispersion=0.0035`, `Fit=True`)
      4. `CompositorNodeColorBalance` (`Type='Lift/Gamma/Gain'`, bayangan *teal* `Lift=(0.955, 0.992, 1.038)`, *midtone* `Gamma=(0.995, 1.0, 1.005)`, sorotan hangat *amber* `Gain=(1.048, 1.004, 0.952)`)
      5. **Soft Vignette** (`CompositorNodeEllipseMask` `Size=(0.94, 0.94)` → `CompositorNodeBlur` `Fast Gaussian`, `Separable=True` → `ShaderNodeMix` `MULTIPLY`, `Factor=0.24`)
      6. **B&W Impact Frame** (`ShaderNodeValToRGB` `CONSTANT` → `ShaderNodeMix`, `Factor` 0→1 saat puncak pukulan).
    - **Manajemen Warna:** `view_transform = 'AgX'` (`AgX - High Contrast` / `AgX - Punchy`).

### Guardrail Performa & Anti-Blackout (Blender 5.3.1 Metal)
- **DILARANG `World Volume Scatter` tak terbatas** di EEVEE (memicu *blackout* langit/HDRI & memperberat render >3×); selalu gunakan *Volumetric Light Cone* lokal aditif (`<0.05 dtk/frame`).
- **Jebakan Socket Ganda Blender 5.3.1:** Pada `CompositorNodeColorBalance` dan `ShaderNodeMix`, beberapa *input* memiliki nama sama (`Lift`, `Gamma`, `Gain`, `A`, `B`) dengan tipe berbeda (`VALUE` vs `RGBA`). Selalu pilih socket berdasarkan pasangan `(name, type)` (mis. `("Lift", "RGBA")`), jangan pernah mengandalkan indeks nama mentah `inputs["Lift"]`.
- **Target Budget Render Metal GPU:** Dengan `taa_render_samples = 16`, `ShaderNodeAmbientOcclusion.samples = 4` (efektif 64 *ray/px* lewat TAA), `Glare Quality = 'Medium'`, dan `Fast Gaussian` vignette, 1 frame penuh **1080×1920** dengan seluruh 12 Pilar wajib selesai di **`<= 1.5 dtk/frame`** (terverifikasi `1.33 dtk/frame`).

---

## 6. ATURAN EKSTRAKSI REFERENSI VIDEO: TIRU TEMPO & PACING, DILARANG MENJIPLAK ISI ("ANTI PLEK KETIPLEK")

> **Prinsip Mutlak Studio:** Setiap kali user mengirim **1 atau 2 video referensi (Reels / TikTok / Shorts)**, agen WAJIB hanya mengekstrak **arsitektur ritme, tempo potongan, dan psikologi retensinya** — dan **DILARANG KERAS menjiplak plot, latar tempat, karakter, kostum, properti, maupun *punchline* secara plek ketiplek!**

### A. Yang WAJIB Diambil dari 1–2 Video Referensi (Pola Tempo & Ritme)
Saat menerima tautan/file video referensi, tim riset & sutradara wajib membuat **Peta Tempo Referensi** berisi 7 parameter murni berikut:
1. **Durasi & Struktur Babak (*Beat Map*):** Detik ke berapa *hook* dibuka (`0–3 dtk`), kapan eskalasi 1/2/3 terjadi, kapan klimaks meledak, dan berapa detik *comedy tag* penutup sebelum *loop*.
2. **Ritme Potongan (*Average Shot Length / Cut Rhythm*):** Berapa detik rata-rata setiap shot (`1.2–2.8 dtk` di hook, `0.4–0.8 dtk` di potongan aksi cepat, `2.0–3.2 dtk` di momen *deadpan*).
3. **Penempatan *Vacuum Silence* & Kontras Energi Audio:** Kapan musik memuncak, kapan dipotong hening total (`0.25–0.45 dtk`) tepat sebelum *one-liner*, dan kapan *sub-bass impact* jatuh.
4. **Kontras Skala Kamera (*Scale Jump*):** Pola perpindahan *focal length* & skala (mis. *Extreme Close-Up* `65–85 mm` → *Wide Epic* `22–28 mm` → *Dutch-Angle* tegang → *Macro* properti).
5. **Pergeseran Suhu Warna antar Babak:** Pola perubahan palet warna sebagai penanda babak tanpa teks penjelas (mis. Senja Hangat → Neon Dingin → Apokalips Merah → Kosmik Ungu → Senja Hangat).
6. **Kepadatan Kata & *Pacing* Subtitel:** Berapa kata per potongan layar (maks 2 baris, 2–6 kata), kapan muncul aksen warna/ukuran besar, dan posisi zona aman 9:16.
7. **Mekanisme *Seamless Loop*:** Bagaimana kalimat & *framing* detik terakhir menyambung mulus ke detik `00:00`.

### B. Yang DILARANG KERAS Dijiplak dari Referensi (Wajib 100% Orisinal)
- **DILARANG** menyalin karakter, profesi, kostum, dunia/latar tempat, jenis musuh, properti *gag*, maupun terjemahan mentah dialog dari video referensi.
- **Wajib Uji Orisinalitas Sebelum Produksi:** Sebelum masuk ke tahap naskah & render, sutradara wajib memastikan 100% unsur berikut adalah **ciptaan asli khas Indonesia**: (1) Lokasi & atmosfer dunia, (2) Desain & siluet karakter + *signature gag*, (3) Jenis ancaman/konflik & cara penyelesaian absurdnya, (4) Dialog natural bahasa Indonesia (bukan terjemahan Inggris), dan (5) *Ending* komedi yang langsung dimengerti penonton Indonesia dalam 1 detik.

---

## 7. Standar Render Utama Studio: Blender 5.3.1 `BLENDER_EEVEE` Raytracing + Pustaka Aset Fotorealistis CC0 (Tanpa NVIDIA)

- **Sumber Konfigurasi Utama:** Seluruh skrip & agent WAJIB membaca **`Cerita-AI/.env`** (`RENDER_ENGINE=BLENDER_EEVEE`, `EEVEE_USE_RAYTRACING=1`, `EEVEE_USE_FAST_GI=1`, `EEVEE_SAMPLES=12`, `EEVEE_FRAME_FORMAT=JPEG` `q=96`).
- **Modul Siap Pakai:** Gunakan [`Studio/Alat/photoreal_eevee_mac.py`](Studio/Alat/photoreal_eevee_mac.py):
  - `configure_photoreal_eevee_mac(scene)` → mengaktifkan `BLENDER_EEVEE` + `use_raytracing = True` (`SCREEN`, `resolution_scale='2'`, *spatial + bilateral denoise*) + `use_fast_gi = True` (`GLOBAL_ILLUMINATION`) + `AgX - Medium High Contrast` + Motion Blur + output hemat SSD Mac.
  - `load_hdri_world(scene, hdri_id)` → memilih dari 4 HDRI 2K CC0 (`spruit_sunrise`, `canary_wharf`, `kiara_1_dawn`, `kloppenheim_06_puresky`).
  - `build_photoreal_pbr(mat_name, texture_id, wet_puddles=True/False)` → membangun material 2K Diffuse×AO + Roughness + Normal + opsional genangan air cermin dari 6 set PBR CC0 (`asphalt_02`, `concrete_floor_worn_001`, `forrest_ground_01`, `brown_mud_leaves_01`, `painted_plaster_wall`, `rust_coarse_01`).
  - `import_photoreal_model(model_id)` → mengimpor 5 model 3D alam/foliage foto-realistis CC0 (`grass_medium_01`, `fern_02`, `rock_moss_set_01`, `tree_small_02`, `potted_plant_02`) dari `Studio/Assets-Photoreal/`.
- **Aturan Anti-Komposisi Berulang & Keterbacaan (Audit V4):**
  1. Dilarang mengulang *framing* kamera identik 3× berturut-turut untuk aksi yang sama (wajib variasi *wide* / *medium* / *close-up* / *low-angle*).
  2. Properti *foreshadowing* wajib ditempatkan di luar zona aman subtitel (`Y < 1280 px` pada frame `1080×1920`).
  3. Karakter atau ancaman berukuran raksasa/berwarna gelap wajib memiliki *rim/backlight* atau kontras atmosfer yang membuat siluetnya terbaca dalam `< 0,5 detik`.

---

## 8. Standar Kamera Organik Anti-Kaku (`Studio/Alat/camera_rig_cinema.py` — 0% Beban GPU)
Semua shot 3D Blender WAJIB memakai modul [`Studio/Alat/camera_rig_cinema.py`](Studio/Alat/camera_rig_cinema.py) (hasil bedah [`Studio/Riset/RINSLY-CAMERA-AND-MOTION-BREAKDOWN.md`](Studio/Riset/RINSLY-CAMERA-AND-MOTION-BREAKDOWN.md)) agar gerak kamera terasa hidup seperti kameramen sungguhan tanpa menambah waktu render:
1. **Nol Kamera Mati:** Setiap shot wajib memiliki 2-lapis *handheld breathing* halus + *micro push-in/truck* (`preset_deadpan_breathing`, `preset_ots_reverse`).
2. **Dilarang Gerak Linear Kaku:** Semua *zoom* dan *pan* wajib memakai kurva *Snap-and-Settle* (`expo_out` / `back_out` dengan overshoot ~4% di `preset_snap_crash_zoom` & `preset_whip_pan`).
3. **Impact Shake Eksponensial:** Setiap ledakan/tumbukan memakai `impact_frames=[(f, strength)]` dengan peluruhan `exp(-8.5 * dt)` (0,4–0,55 dtk) — bukan getaran konstan.
4. **Foreground Parallax:** Tempatkan 1 elemen dekat lensa (bahu karakter, tiang, bantal, bingkai pintu, bibir atap) dipadu `preset_parallax_truck` (geser samping `12–35 cm`) agar kedalaman 3D langsung terasa.
5. **Kontras Tempo Sesuai Genre:** Aksi/ancaman = potongan cepat (`0,7–1,4 dtk`) + `preset_epic_low_angle` (`24–28 mm`, *dutch tilt*); momen *deadpan* Asep / drama emosional = tahan lebih tenang (`2,2–3,2 dtk`) dengan `preset_deadpan_breathing` agar *punchline* dan emosi sampai.

---

## 9. Unified Single Animated Mouth (Hapus Bibir Sculpture Kaku) & 10-Character Master Rig Vault (Standar V6)
**Sumber Kebenaran:** [`Studio/Master-Rigs/character_registry.json`](Studio/Master-Rigs/character_registry.json) & [`Studio/Engine-V6-Lab/`](Studio/Engine-V6-Lab/).

### A. Aturan Mutlak 1 Mulut Tunggal (HAPUS TOTAL Bibir Sculpture Kaku Bawaan GLB!)
1. **Ratakan 100% Bibir Sculpture Bawaan KayKit:** Mesh kepala bawaan `Protagonist_A/B.glb` memiliki pahatan (sculpture) lekuk senyum miring kaku yang tidak bisa bergerak — membuat tokoh tampak selalu nyengir saat sedih/tegang dan meninggalkan bekas garis ganda di pipi saat mulut bicara dipasang. **WAJIB ratakan (*Laplacian smooth / surface projection* + *recalculate normals*) area mulut depan mesh `Head` (`1.30 < z < 1.49, y < -0.34, |x| < 0.23`) sampai kulit wajah 100% mulus seperti kulit pipi!**
2. **Pakai HANYA 1 Mulut Animasi Flat/Stylized untuk Diam maupun Bicara:**
   - **Saat Diam (`v <= 0.025`, narasi / monolog batin):** Mulut animasi **TETAP TAMPIL** sebagai **1 garis bibir flat/matte bersih yang tertutup rapat** (rongga dalam/gigi/lidah tertutup rapat tidak terlihat, tanpa kilap plastik, dan garis bibirnya bisa melengkung ekspresif mengikuti emosi `Neutral`, `Grief/Sad`, `Anger`, `Resolve`, atau `Smirk`!).
   - **Saat Bicara (`v > 0.025`):** Mulut yang sama membuka mulus mengikuti penutupan konsonan `B/M/P` + `spectral_visemes` (`wide` vs `narrow`), memperlihatkan rongga gelap, gigi atas rapi, dan lidah — tanpa pernah berganti-ganti antara 2 bibir berbeda!
3. **Material Bibir Matte Natural:** Warna garis/tepi bibir mengikuti `skin_color * 0.58` (`roughness = 0.85`, `specular = 0.15`) — **dilarang** warna pink terang atau putih plastik.
4. **Sembunyikan Mesh Bawaan Non-Drama:** `Protagonist_A_Backpack`, `Protagonist_B_Backpack`, dan `Protagonist_B_Cap` wajib `hide_render = True` pada seluruh tokoh drama perkotaan.

### A.1 Lengan, tangan dan ekspresi netral V6 · 30 Desember 2026

- Pilih panjang lengan per kostum dan pertahankan antarpotongan. Dalam benchmark, Damar memakai kemeja lengan panjang (`sleeve="long"`) dan Bagas lengan pendek (`sleeve="short"`). Kain panjang mengikuti siku hingga pergelangan. Pada lengan pendek, kulit tersambung dari ujung kain sampai telapak. Hindari manset lepas yang terlihat seperti gelang. Aksesori cerita seperti jam Om Aris tetap mengikuti desain tokoh.
- Pertahankan tiga jari chibi beruas dan satu ibu jari. Periksa tampak depan dan samping saat tangan turun, siku menekuk, menggenggam dan melepas.
- Wajah netral memakai satu garis dengan kelengkungan dasar `0.0` dan kedua ujung sejajar. Utamakan tatapan, kelopak dan alis untuk menyampaikan reaksi. Lengkungkan mulut sesuai emosi yang diarahkan. Saat narasi, mulut tertutup tetap boleh berekspresi. Periksa dengan mematikan audio.
- [Perbandingan lengan pada rig Damar](Studio/Engine-V6-Lab/Output/QC/sleeves/Damar-Lengan-V6.png) · [Hasil uji gerak](Studio/Engine-V6-Lab/Output/QC/sleeves/validation.json). Eksperimen busana di folder QC perlu persetujuan sebelum dipakai di episode.

### B. Pustaka 10 Master Rig Permanen (`Studio/Master-Rigs/`)
Semua skrip shot wajib menautkan karakter lewat `link_master_character()` (`Library Linking` + `override_hierarchy_create`) agar konsisten 100% lintas episode:

| # | ID Registry | File `.blend` & Collection | Profil Gender | Peran & Ciri Visual Utama |
| :-: | :--- | :--- | :-: | :--- |
| 1 | `asep` | `Master_Asep.blend` (`CHAR_Asep`) | `male` | Bang Asep Classic Cosmic / Cameo Pos Kopi 23:14 |
| 2 | `asep_jamet` | `Master_Asep_JametCool.blend` (`CHAR_AsepJamet`) | `male` | Bang Asep V5 Jamet Cool (Comma Hair, Kacamata Cengdem, Kalung Perak) |
| 3 | `dedi` | `Master_Dedi.blend` (`CHAR_Dedi`) | `male` | Dedi — Best Friend / Sidekick Komedi |
| 4 | `damar` | `Master_Damar.blend` (`CHAR_Damar`) | `male` | Damar (27) — Protagonis Dingin Pajak & Akta (Kacamata, Kemeja Arang) |
| 5 | `aris` | `Master_Aris.blend` (`CHAR_Aris`) | `male` | Om Aris (49) — Antagonis Batik Marun, Kumis & Jam Emas |
| 6 | `bagas` | `Master_Bagas.blend` (`CHAR_Bagas`) | `male` | Bagas (28) — Sepupu Bermuka Dua (Jambul Quiff, Polo Biru) |
| 7 | `hendra` | `Master_Hendra.blend` (`CHAR_Hendra`) | `male` | Pak Hendra (52) — Kepala Montir Senior (Wearpack Biru Pudar) |
| 8 | `ibu` | `Master_Ibu.blend` (`CHAR_Ibu`) | `female` | Ibu / Wanita Paruh Baya Indonesia (Ibu Damar — SB01 Part 7 & Drama) |
| 9 | `sari` | `Master_Sari.blend` (`CHAR_Sari`) | `female` | Sari — Wanita Muda Indonesia (Protagonis/Pasangan Drama & Komedi) |
| 10 | `alien_cmd` | `Master_AlienCmd.blend` (`CHAR_AlienCmd`) | `any` | Alien Commander / Sci-Fi Boss |
