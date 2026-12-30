# AURA-VIDEO V4 · MASTER PRODUKSI FILM 12-PILAR: "ASEP: AURA JOMOK ATAP LANGIT"

**Format:** Vertikal 9:16 (`1080 × 1920`, `24 fps` sinema, `64.88 detik` / `1.557 frame`, *Seamless Infinite Loop*)  
**Standar Visual Permanen:** **12 Pilar Rendering Sinema Blender 5.3.1 (Dari Game ke Film)** — juga terkunci permanen di [`RULES-VISUAL-3D-SINEMA.md`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/RULES-VISUAL-3D-SINEMA.md)  
**Mesin Suara Super Manusia:** **Hybrid Studio Neural Anchor (`edge-tts` MultilingualNeural) → `VoxCPM2-4bit` (`cfg=2.0`, `steps=20`) + `instruct` Akting Bahasa Indonesia Pendek + 4 Stem SFX Sub-Bass IMAX Menggelegar (`-15.02 LUFS / -1.00 dBTP`)**  
**Folder Google Drive Studio:** [`Cerita-AI-Video-Studio/Aura-Video-Asep`](https://drive.google.com/drive/folders/1-fOiKepmcCjiCRI7cEGnTWtkZuvwZE44)

---

## 1. Standar 12 Pilar Sinema yang Diimplementasikan Penuh pada V4 (`cinema_12pillars_v4.py`)

> *"Same road, twelve words later — turning a game into a film."* Seluruh 12 teknik sinematografi 3D berikut aktif nyata pada setiap frame Blender 5.3.1 Metal GPU ([`V3-Bible/cinema_12pillars_v4.py`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/V3-Bible/cinema_12pillars_v4.py)):

| # | Pilar Sinema | Implementasi Nyata di Blender 5.3.1 Metal (`render_aura_v4.py`) |
| :-: | :--- | :--- |
| **1** | **Procedural Noise** | Masker genangan air hujan 3D *Object-space* pada dak beton atap, awan badai 4D bergerak, kabut volumetrik berputar, dan *micro-breakup* kayu/parapet. |
| **2** | **Normal Maps** | Peta normal 2K Poly Haven (`concrete_nor.jpg`, `wood_nor.jpg`) menekan pori beton, serat papan dipan kayu, dan merata halus (*meniscus*) khusus di area genangan air (`0.92 → 0.04`). |
| **3** | **Roughness Maps** | Pemisahan kontras kekasaran ekstrem: **genangan air hujan bak cermin (`Roughness 0.04` + `Coat 0.85`)** tepat berdampingan dengan beton lembap kasar (`Roughness 0.64–0.86`). |
| **4** | **Ambient Occlusion** | `ShaderNodeAmbientOcclusion` (`samples=4`) dikalikan ke *Base Color* pada dak beton, dipan kayu, parapet, serta diinjeksi ke seluruh material karakter (`inject_sss_and_ao_on_character`) untuk bayangan kontak pekat di bawah sepatu, bantal, sandal, dan lipatan baju. |
| **5** | **HDRI Sky** | **Dual-Path World Shader**: 3 HDRI 2K Poly Haven (`the_sky_is_on_fire_2k.hdr`, `shanghai_bund_2k.hdr`, `rogland_moonlit_night_2k.hdr`) menggerakkan pantulan & cahaya lingkungan fisik, sementara langit kamera memakai langit malam bergaya sinema berawan & bintang Voronoi. |
| **6** | **Soft Shadows** | Lampu lentera gantung amber ber-radius besar (`shadow_soft_size = 0.52`), *Portrait Area Key* (`size = 2.0`), dan *Moon Rim Sun* (`angle = 3.2°`) + `shadow_ray_count = 2` menghasilkan penumbra bayangan lembut alami. |
| **7** | **Planar Reflection** | Probe refleksi planar EEVEE sejati (`bpy.data.lightprobes.new(..., type='PLANE')` di `Z = 0.005 m`) yang memantulkan UFO, sinar zamrud, lentera, sepatu, dan 4 cincin prismatik langsung di atas genangan atap basah! |
| **8** | **Subsurface Scattering (SSS)** | Injeksi kulit hangat (`Subsurface Weight = 0.26`, `Radius = (1.0, 0.38, 0.20)`, `Scale = 0.045`) pada wajah, tangan, telinga, dan kelopak mata Asep & Dedi agar cahaya lentera berpendar organik menembus kulit (tidak terlihat plastik). |
| **9** | **Particles** | 68 partikel debu cahaya senja melayang (`FX_TwilightMotes`) + 180 percikan plasma kecepatan tinggi (`VFX_Sparks`) + bara meteor magma & kembang api UFO. |
| **10** | **Volumetric Light** | Dua kerucut *Volumetric God-Ray* aditif ber-Fresnel + kabut 4D (tanpa tepi keras & tanpa meredupkan langit): **Kerucut Cahaya Lentera Amber** di atas atap + **Kerucut Sinar Traktor Zamrud UFO** raksasa! |
| **11** | **Motion Blur** | `use_motion_blur = True` dengan `motion_blur_shutter = 0.55` untuk sensasi kecepatan nyata saat Sandal Swallow melesat, tepokan tangan, dan Titan terpental! |
| **12** | **Cinema Color Grade** | Compositor Blender 5.3.1 (`CompositorNodeColorBalance` *Lift/Gamma/Gain* bayangan biru-teal + sorotan emas-amber, *Soft Edge Vignette*, HDR *Bloom*, *Anamorphic Streaks*, *Chromatic Aberration*, dan 2-frame *B&W Impact Flash*). |

---

## 2. Daftar Perbaikan Kunci Revisi V3 → V4

1. **Kelopak Mata 3D Animasi Nyata pada Asep (`attach_eyelids` + `set_eyelids`):**
   - Saat tidur (`Hook`, `Babak 1`, `Vacuum Silence #1 & #2`, `Ending`): **kedua kelopak mata 100% tertutup damai (`⌣ ⌣`)** lengkap dengan lengkungan bulu mata tidur & kulit *SSS* serasi.
   - Saat Babak 2 (`hip_pop_one_eye`): **kelopak kiri terbuka mulus (`1.0`) memancarkan kilau emas anamorfik sementara kelopak kanan tetap merem (`0.0`)!**
   - Saat Klimaks Babak 3 (`asep_stand` → *"Terus goyang dikit"* → `hip_snap`): **kedua mata terbuka setengah *cool half-lidded* (`0.62, 0.62`)** lalu kembali merem pulas saat ending.
2. **0% Kolisi Tidur & 0% Potong Tepi Layar:**
   - Seluruh pose tidur (`Jomok_SideLounge`, `Jomok_BackhandSwat`) diverifikasi matematis di Blender: `Body min_Z ∈ [0.457, 0.465]` (tepat di atas dipan kayu `Z = 0.45`), `Head min_Z ∈ [0.554, 0.571]` (tepat di atas bantal biru `Z = 0.57`), serta *framing* diperlebar (`31–32.5 mm`) agar 100% topi, wajah, bantal, *sculpted cartoon gyatt*, dan sepasang Sandal Jepit Swallow masuk bingkai dengan margin lega.
3. **Akting Karakter Sekunder (Dedi) 100% Bermotivasi (Nol Lari Acak):**
   - `Idle_A` menjaga atap → `Waving` memperingatkan Alien → **`Dedi_DuckCover`** merunduk melindungi kepala saat laser meledak → **`Dedi_PoleCling`** bergelantungan di tiang lampu dengan sudut *Dutch-angle `-6.5°`* saat Lubang Hitam menyedot → **`Dedi_KneelRelief`** berlutut mengatur napas lega → **`Dedi_AweGasp`** terpukau memegang pipi saat Titan 28 m & ledakan 4 cincin prismatik.
4. **Ending Komedi 100% Jelas & Langsung Bikin Ngakak (Nol Jargon "Titik Koordinat"):**
   - Komandan Alien muncul langsung mengintip dari balik parapet atap sambil **mengibarkan Bendera Putih Menyerah 3D (`Prop_WhiteFlag`)** dan mulut 3D *lip-sync* 1:1 berkata jernih: ***"Ampun Bang Asep! Kita salah alamat! Lanjut bobo cantiknya, Bang!"*** → meluncur mulus kembali ke **Frame 0** (*"Dan itulah alasannya..."*).
5. **Efek Visual & Audio Jauh Lebih Menggelegar (True-Stereo IMAX Sub-Bass):**
   - 4 stem SFX stereo baru (`sfx_v4_sass_swat`, `sfx_v4_sandal_cork`, `sfx_v4_time_freeze` dengan orkestra **BRAAM** `46+92+138 Hz`, dan `sfx_v4_hip_snap_nuke` dengan dentuman `28–36 Hz` + petir stereo + koor prismatik + *DING!* bintang) dipadu 4 cincin gelombang kejut prismatik & 180 percikan plasma.

---

## 3. Manifest Aset & Output V4

- **Video Final Full-HD V4:** [`Output-V4/Aura-Video-V4_Asep-Cinema12-Jomok_HD.mp4`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Output-V4/Aura-Video-V4_Asep-Cinema12-Jomok_HD.mp4) (`1080×1920`, `24 fps`, `64.88 dtk`, `h264_videotoolbox -q:v 76`, subtitel *Georgia Bold* auto-fit)
- **Contact Sheet 12 Keyframe V4:** [`Output-V4/QC/contact_sheet_aura_v4_12kf.png`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Output-V4/QC/contact_sheet_aura_v4_12kf.png)
- **Modul 12 Pilar Sinema:** [`V3-Bible/cinema_12pillars_v4.py`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/V3-Bible/cinema_12pillars_v4.py) & [`RULES-VISUAL-3D-SINEMA.md`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/RULES-VISUAL-3D-SINEMA.md)
- **Modul Rig, Kelopak Mata, Gyatt & Properti:** [`V3-Bible/rig_and_props_v3.py`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/V3-Bible/rig_and_props_v3.py) (`test_v4_eyelids_and_bed.png`)
- **Master Audio & Lip-Sync V4:** [`Assets/Audio-V4/Aura_V4_Asep_master.wav`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Audio-V4/Aura_V4_Asep_master.wav) · [`timeline_aura_v4.json`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Audio-V4/timeline_aura_v4.json) · [`lipsync_aura_v4.csv`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Audio-V4/lipsync_aura_v4.csv)
- **Proyek Blender 5.3.1 V4:** [`Assets/Blender-V4/Asep_Cinema12_V4.blend`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Blender-V4/Asep_Cinema12_V4.blend) · [`render_aura_v4.py`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Blender-V4/render_aura_v4.py) · [`mux_serif_subtitles_v4.swift`](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Aura-Video/Assets/Blender-V4/mux_serif_subtitles_v4.swift)
