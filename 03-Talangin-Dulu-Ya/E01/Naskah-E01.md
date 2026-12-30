---
schema_version: "director-md/1.0"
series_id: "03-Talangin-Dulu-Ya"
episode_id: "E01"
title: "Temen Gue Ngaku Bokek"
genre: "Raw Internal-Monologue + Convo Comedy"
format: "9:16_vertical"
resolution: "720x1280"
fps: 30
target_duration_sec: 40.0
character_style: "Studio_Designer_Vinyl_3D"
tts_engine_target: "mlx-community/VoxCPM2-4bit"
tts_punctuation_rule: "ZERO_ELLIPSIS_REAL_PYTHON_SILENCE"
profanity_mode: "RAW_OR_BLEEP_DUAL_STEM"
subtitle_safe_zone: "y:64%_to_76%_x:8%_to_84%"
loudness_target_lufs: -15.0
muted_proof_status: "PASS"
---

# Film 03 · *Talangin Dulu Ya* — Episode 01: "Temen Gue Ngaku Bokek"

> **Aturan TTS:** Nol `...` di teks input! Semua jeda `[PAUSE]` dipisah menjadi klip kalimat terpisah dengan hening nyata di Python agar intonasi 100% tajam dan tidak oleng.
> **Premis:** Di kafe, Rafi ngaku bokek minta ditalangin bill sambil pamer sepatu baru, es matcha mahal, dan tas merah ngejreng. Di luar Dika senyum manis; di dalam kepalanya, gunung berapi meledak.

---

### [B01 · 00.0–04.5 · 4.5s] · [ARC: HOOK — INTERNAL MONOLOGUE (BERSIH DI 3 DTK AWAL)]
- **CAMERA:** `ECU Red Shopping Bag + Struk Kafe -> Snap Punch-In MCU Dika (frozen polite smile)` | `Eye-Level` | `50mm -> 62mm` | `Crisp 1-frame snap zoom`
- **LIGHTING:** `Cafe_Daylight_Neutral (5400K IBL + Metal SSAO)` → snaps to `Inner_Rant_Desat (cool fill + subtle crimson rim)`
- **ACTING & BLOCKING:**
  - Rafi menaruh tas belanja merah mengilap tepat di sebelah struk kafe.
  - Dika menatap tas itu dengan senyum tipis **membeku** (mulut DIAM — tidak bergerak saat VO batin!). Alis kanannya berkedut halus.
- **DIALOGUE & PROSODY:**
  - `DIKA (_VO_)` | `Anchor: Dika_Anchor.wav` | `Emotion: deadpan_dry_jakarta_rant` | `Pace: 5.0 syl/s`
  - Line 1A: `Gila. Temen gue satu ini emang paling muka tembok se-Jakarta.`
  - `SUB_TEXT:` `Temen gue satu ini` / `paling muka tembok se-Jakarta.`
- **AUDIO & SFX:** Lo-fi kafe hangat (`-17 dB`) → *hard stop* `0,12 dtk` + *snap shutter* saat masuk VO batin *close-mic*.
- **RETENTION CHECK:** *Loop #L1:* "Kenapa temennya disebut paling muka tembok?" · **Tes 0% Vol:** PASS (tas belanja mewah ditaruh persis sebelah struk + kedutan mata Dika).

---

### [B02 · 04.5–11.5 · 7.0s] · [ARC: LIVE CONVO SNAP — FAKE-POLITE SETUP]
- **CAMERA:** `MS Two-Shot Across Cafe Table` | `Eye-Level` | `38mm eq` | `Steady natural convo` | `Hard Cut`
- **LIGHTING:** `Cafe_Daylight_Neutral (5400K IBL, Key:Fill 2.5:1, nol kuning pekat)`
- **ACTING & BLOCKING:**
  - Rafi menyender santai, mengetuk jam tangan besarnya sambil cengengesan sok akrab, lalu menggeser struk ke arah Dika.
  - Dika mengangguk cepat dengan senyum *nggak enakan* sambil mengangkat tangan sopan.
- **DIALOGUE & PROSODY:**
  - `RAFI (LIVE)` | `Anchor: Rafi_Anchor.wav` | `Emotion: breezy_smug_jaksel` | `Pace: 4.8 syl/s`
  - Line 2A: `Bro, cashflow gue lagi ketahan nih. Lagi bokek parah.`
  - `[PAUSE 0.22s]`
  - Line 2B: `Lo talangin dulu ya yang ini?`
  - `[PAUSE 0.25s]`
  - `DIKA (LIVE)` | `Anchor: Dika_Anchor.wav` | `Emotion: overly_polite_people_pleaser` | `Pace: 4.5 syl/s`
  - Line 2C: `Oh, iya santai aja, Raf. Gampang kok.`
  - `SUB_TEXT:` `"Cashflow gue lagi ketahan. Lo talangin dulu ya?"` → `"Oh, iya santai aja, Raf."`
- **AUDIO & SFX:** Lo-fi kafe kembali mengalir lembut (`-18 dB`) + suara gelas es teh & kertas struk digeser.
- **RETENTION CHECK:** *Loop #L1:* Kontras sopan luar vs meledak dalam siap meletus. **Tes 0% Vol:** PASS.

---

### [B03 · 11.5–21.0 · 9.5s] · [ARC: ESCALATION — RAW INTERNAL RANT (BANGSAT / ANJING)]
- **CAMERA:** `3 Rapid Whip-Punch Inserts (Sepatu Baru -> Es Matcha -> Tas Merah) -> Tight CU Dika Frozen Smile` | `58mm -> 72mm` | `Sharp rhythmic cuts`
- **LIGHTING:** `Inner_Rant_Volcano` (`Key 5800K desaturated -40%` + `Crimson Rim #D9383A 45%` + `Metal SSAO 1.55`)
- **ACTING & BLOCKING:**
  - Kamera menyambar cepat: sepatu kets baru Rafi masih bersih, gelas matcha ukuran jumbo, lalu tas belanja merah ngejreng.
  - Balik ke wajah Dika: senyum manisnya tetap menempel kaku di luar (mulut DIAM), tetapi matanya menyipit tajam bergetar.
- **DIALOGUE & PROSODY:**
  - `DIKA (_VO_)` | `Anchor: Dika_Anchor.wav` | `Emotion: volcanic_fast_jakarta_sarcastic_rage` | `Pace: 5.5 syl/s`
  - Line 3A: `Bokek? Bokek bapak lo!`
  - `[PAUSE 0.18s]`
  - Line 3B: `Sepatu baru, matcha segalon, tas merah ngejreng!`
  - `[PAUSE 0.20s]`
  - Line 3C *(RAW / optional bleep at `bangsat`)*: `Isinya apaan, bangsat!`
  - `[PAUSE 0.22s]`
  - Line 3D *(RAW / optional bleep at `anjing`)*: `Utang lo bulan lalu aja belum lunas, anjing!`
  - `SUB_TEXT:` `Bokek bapak lo!` → `Sepatu baru, matcha segalon, tas merah!` → `Isinya apaan, b*ngsat!` → `Utang bulan lalu belum lunas, anj*ng!`
- **AUDIO & SFX:** Musik mati mendadak jadi *sub-bass rumble* `55 Hz` + detak jantung cepat + 3 *whoosh* tajam tiap potong barang pamer. (Tersedia mode **Raw** dan **Bleep** untuk `bangsat`/`anjing`).
- **RETENTION CHECK:** *Loop #L2:* "Apakah Dika bakal kelepasan ngamuk di depan Rafi?" **Tes 0% Vol:** PASS (3 bukti visual barang mahal + wajah Dika membeku merah).

---

### [B04 · 21.0–27.5 · 6.5s] · [ARC: CLIMAX — NEAR-SLIP CONVO!]
- **CAMERA:** `MCU Dika (tight) -> Two-Shot Snap` | `Slightly Low 5° -> Eye-Level` | `55mm -> 40mm`
- **LIGHTING:** `Inner_Rant_Volcano` → **SNAP BACK** to `Cafe_Daylight_Neutral (5400K)` right on the voice pitch jump!
- **ACTING & BLOCKING:**
  - Tangan Dika meremas struk sampai kusut. Mulutnya mulai terbuka marah, badan condong maju...
  - Tepat saat Rafi menoleh heran, Dika panik menarik rem, bahu langsung turun sopan, senyum lebar palsu, menunjuk sepatu Rafi!
- **DIALOGUE & PROSODY:**
  - `DIKA (LIVE)` | `Anchor: Dika_Anchor.wav` | `Emotion: snapping_angry_then_instant_fake_sweet`
  - Line 4A *(loud tense onset)*: `Eh Raf, lo tuh beneran—` *(cut clean 0.12s!)*
  - Line 4B *(high-pitched forced cheerful)*: `—lucu banget sih sepatunya! Beli di mana?`
  - `SUB_TEXT:` `"Eh Raf, lo tuh beneran—"` → `"—lucu banget sepatunya! Beli di mana?"`
- **AUDIO & SFX:** Riser ketegangan memuncak lalu **potong hening total `0,12 dtk`** tepat sebelum nada suara Dika melompat ceria + *chime* kafe canggung.
- **RETENTION CHECK:** Komedi kelepasan yang sangat *relate* untuk budaya *nggak enakan*. **Tes 0% Vol:** PASS.

---

### [B05 · 27.5–33.0 · 5.5s] · [ARC: PEREDAAN — AWKWARD DEAD-INSIDE BREATH]
- **CAMERA:** `MCU Rafi (smug) -> Slow Push-In CU Dika (soul leaving body)` | `50mm -> 65mm`
- **LIGHTING:** `Cafe_Daylight_Neutral` (Rafi terang ceria) → sedikit redup tenang pada wajah Dika.
- **ACTING & BLOCKING:**
  - Rafi membusungkan dada bangga, sama sekali tidak sadar sedang disumpahi.
  - Dika mengangguk pelan sekali, mata kosong pasrah (`1.0s` jeda hening canggung).
- **DIALOGUE & PROSODY:**
  - `RAFI (LIVE)` | `Anchor: Rafi_Anchor.wav` | `Emotion: proud_oblivious_smug`
  - Line 5A: `Wah, thanks Bro! Hasil self-reward nih. Rezeki anak sholeh.`
  - `[PAUSE 0.45s]` *(Peredaan canggung — hanya suara sendok es teh beradu pelan!)*
  - `DIKA (LIVE)` | `Anchor: Dika_Anchor.wav` | `Emotion: flat_dead_inside_polite`
  - Line 5B: `Hehe. Mantap.`
  - `SUB_TEXT:` `"Hasil self-reward nih. Rezeki anak sholeh."` → `"Hehe. Mantap."`
- **AUDIO & SFX:** Hening kafe tipis + bunyi es batu di gelas (`clink`) saat Dika menatap hampa.
- **RETENTION CHECK:** Memberi napas komedi sebelum pukulan terakhir. **Tes 0% Vol:** PASS.

---

### [B06 · 33.0–40.0 · 7.0s] · [ARC: RISING RE-HOOK CLIFFHANGER]
- **CAMERA:** `MS Table -> Sharp Rack-Focus ECU Phone Notification + Dika's Dark Eyes` | `45mm -> 70mm`
- **LIGHTING:** `Cafe_Daylight_Neutral` → `Dark_Menace_Rim` saat notifikasi HP bergetar.
- **ACTING & BLOCKING:**
  - Rafi santai menggeser **kotak kue/croffle tambahan** ke atas struk Dika sambil cengengesan.
  - HP Dika di meja menyala dengan notifikasi merah: **`TAGIHAN PAYLATER JATUH TEMPO HARI INI`**.
  - Dika menarik napas dalam pelan, mata menatap lurus ke kamera (*fourth-wall `@bob.figures.it.out` glance!*).
- **DIALOGUE & PROSODY:**
  - `RAFI (LIVE)` | `Anchor: Rafi_Anchor.wav` | `Emotion: casual_shameless`
  - Line 6A: `Oh ya, bungkusin croffle dua buat besok. Masukin bill lo sekalian ya!`
  - `[PAUSE 0.35s]`
  - `DIKA (_VO_)` | `Anchor: Dika_Anchor.wav` | `Emotion: quiet_cold_menace_whisper`
  - Line 6B: `Tarik napas, Dik. Besok gue tagih sekalian sama bunganya.`
  - `SUB_TEXT:` `"Bungkusin croffle dua, masukin bill lo sekalian!"` → `EP 01 · TALANGIN DULU YA` / `Lanjut EP 02: Nagih Utang? →`
- **AUDIO & SFX:** Getar HP *bzzzt* + *sub-drop* rendah + senar komedi tegang naik cepat sebelum *hard cut* tepat di `40.0s`.
- **RETENTION CHECK:** *Loop #L3:* "Gimana cara Dika nagih utang Rafi di Ep 2?" · **Tes 0% Vol:** PASS.
