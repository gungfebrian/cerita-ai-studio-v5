---
schema_version: "director-md/1.0"
series_id: "01R-Empat-Menit"
episode_id: "E01-Demo30s-V3"
title: "Rekor Empat Menit (Demo Produksi 30 Detik)"
format: "9:16_vertical"
resolution: "720x1280"
fps: 30
target_duration_sec: 30.0
character_style: "Coastal_Designer_Vinyl_3D"
primary_persona: "P1_Nadia"
secondary_persona: "P2_Raka"
mute_floor_persona: "P3_Dinda"
register_base: "aku-kamu"
register_shifts:
  - beat: "B04"
    shift_to: "Mbak-Saya"
    reason: "memory_erased_wall"
tts_engine_target: "mlx-community/VoxCPM2-4bit"
subtitle_safe_zone: "y:62%_to_76%_x:10%_to_84%"
loudness_target_lufs: -15.0
true_peak_dbtp: -1.0
muted_proof_status: "PASS"
---

# `01R · Empat Menit` — Demo Produksi 30 Detik (`director-md/1.0`)

> **Premis Inti:** Di Pulau Lamat, beli 20 liter air bayarnya menghapus ingatan tentang orang tersayang. Tiap minggu Bima rela melupakan Sari — dan selalu jatuh cinta lagi dalam 4 menit. Hari ini… rekornya patah di `04:01`.
> **Aturan Kunci:** 100% kronologis, gaya **Coastal Designer-Vinyl 3D** (nol kepala kotak), suara lokal **VoxCPM2-4bit** terkunci dengan jangkar netral-hangat, pergeseran cahaya **2.5:1 Emas Pagi → 7:1 Rembrandt Toska Dingin**, **Hitchcock Dolly Zoom**, jeda **`PEREDAAN`** sebelum **`RE-HOOK`** petunjuk amplop, nol stiker kartun pada momen sedih.

---

### [B01 · 00.0–04.5 · 4.5s] · [ARC: HOOK]
- **CAMERA:** `ECU Copper Plate -> Smooth Pull-Back + L->R Reveal to MCU Two-Shot` | `Eye-Level` | `55mm -> 38mm eq` | `Fluid pull-back revealing Sari (L) holding chrome stopwatch & Bima (R) hovering over plate` | `Open from frame 0`
- **LIGHTING:** `Coastal_Warm_Banter` | `Key 4900K / Fill 2.5:1` | `Rim: Golden Morning #FFD494 (30%)` | `Atmosphere: Sunlit white salt terraces behind turquoise kiosk, floating golden salt dust motes`
- **ACTING & BLOCKING:**
  - *Anticipation (`0.0–0.6s`):* Bima's right mitten-hand hovers 6 cm above gleaming copper plate (4 screws) beside yellow `20 L` jerrycan.
  - *Action (`0.6–4.5s`):* Pull-back reveals Sari leaning playfully on weathered turquoise counter, lifting chrome pocket stopwatch (`00:00`) toward Bima with teasing smirk.
  - *Expression:* Sari warm mischievous grin (FACS AU6+12, bright twin catchlights); Bima relaxed affectionate smile.
  - *Eye Gaze:* `plate (0.0–0.8s) -> bima_eyes (0.8–4.5s)`.
  - *Micro-Pause:* `0.25s` beat right after *"bayarnya ingatan."*
- **DIALOGUE & PROSODY:**
  - `SARI` | `Emotion: warm_playful_teasing` | `Pace: 4.4 syl/s` | `Anchor: Sari_Anchor.wav`
  - Line: `Beli air di sini… bayarnya ingatan. [PAUSE 0.25s] Berapa lama kamu naksir aku lagi?`
  - `SUB_TEXT:` `"Beli air = hapus ingatan."` → `"Berapa lama kamu naksir aku lagi?"`
- **AUDIO & SFX:**
  - *Foley:* Soft coastal waves + wooden kiosk creak (`-24 dB`) + subtle stopwatch metallic *tik* (`-16 dB`).
  - *Music State:* `BLOOM` *(warm acoustic nylon guitar + coastal Rhodes `-17 dB`)*.
  - *Pre-lap:* Clean open.
- **RETENTION CHECK:**
  - *Open Question (#L1):* `"He's about to erase her memory for water — how fast will he fall for her again?"`
  - *Loop State:* `OPEN`
  - *Muted Test (0% Vol):* **PASS** — `20 L` jerrycan + glowing copper plate + stopwatch + clear 4-word caption instantly convey the rule & wager.

---

### [B02 · 04.5–09.6 · 5.1s] · [ARC: WARMTH + QUESTION]
- **CAMERA:** `MCU Two-Shot (Slight L->R Drift)` | `Eye-Level (subtle low 3° warmth)` | `45mm eq` | `Gentle L->R lateral intimacy drift` | `Hard Cut on Smile`
- **LIGHTING:** `Coastal_Warm_Banter` | `Key 4800K / Fill 2.5:1` | `Rim: Golden Amber #FFC97A (35%)` | `Atmosphere: Warm salt-dust bokeh, subtle golden sunbeam across counter`
- **ACTING & BLOCKING:**
  - *Anticipation (`0.0–0.4s`):* Bima chuckles with subtle shoulder bounce, puffing chest fondly.
  - *Action (`0.4–5.1s`):* Bima taps the **cream manila envelope** peeking from his terracotta chest pocket, smile softening into quiet sincerity on *"Tapi Ri…"*. Sari's teasing grin melts into warm fondness.
  - *Expression:* Bima proud grin (`0.0–2.0s`) → tender earnest brow dip (`2.3–5.1s`); Sari attentive warm eyes.
  - *Eye Gaze:* `sari_eyes -> brief glance at chest pocket (2.4s) -> sari_eyes`.
  - *Micro-Pause:* `0.3s` warmth breath before *"Tapi Ri…"*.
- **DIALOGUE & PROSODY:**
  - `BIMA` | `Emotion: warm_fond_chuckle_to_sincere` | `Pace: 4.1 syl/s` | `Anchor: Bima_Anchor.wav`
  - Line: `Empat menit lah, rekor tuh! [PAUSE 0.3s] Tapi Rii… kalau aku nggak nyamperin, naik bus duluan ya.`
  - `SUB_TEXT:` `"Empat menit lah, rekor tuh!"` → `"Kalau aku nggak nyamperin, naik bus duluan ya."`
- **AUDIO & SFX:**
  - *Foley:* Soft cotton pocket pat (`-20 dB`), gentle ocean breeze (`-26 dB`).
  - *Music State:* `SUSTAIN` *(warm acoustic motif `-16 dB`, ducks `-3 dB` under voice)*.
  - *Pre-lap:* `J-CUT`: faint metallic click anticipation `-0.15s` before B03.
- **RETENTION CHECK:**
  - *Open Question (#L1 + #L2 seed):* `"Wait — why is he telling her to take the bus without him, and what's in his pocket envelope?"`
  - *Loop State:* `HOLD + SEED_CLUE`
  - *Muted Test (0% Vol):* **PASS** — warm grin + deliberate pat on chest pocket envelope + gentle serious eye-lock signals affection & hidden contingency.

---

### [B03 · 09.6–13.8 · 4.2s] · [ARC: ESCALATION]
- **CAMERA:** `ECU Copper Plate Press (0.0–1.5s) -> Match Cut to MCU Sari on Pier Bench (1.5–4.2s)` | `Eye-Level` | `65mm -> 50mm eq` | `Subtle micro-push-in as timer approaches 03:59` | `2-Frame Warm White Flash on Water Surge`
- **LIGHTING:** `Nostalgia_Countdown` | `Key 5200K -> 5800K / Fill 3.5:1` | `Rim: Fading Amber -> Cool Neutral` | `Saturation: 0% -> -18% as clock climbs`
- **ACTING & BLOCKING:**
  - *Anticipation (`0.0–0.4s`):* Bima's palm drops decisively onto copper plate.
  - *Action (`0.4–1.5s`):* **2 crisp metallic clicks** + brief 2-frame warm flash + clear water surges into `20 L` jerrycan.
  - *Action (`1.5–4.2s`):* Match-cut to Sari sitting on weathered wooden coastal bench, dangling shoes swinging cheerfully while twirling her **blue pen**; stopwatch HUD climbs `01:12 → 03:45 → 03:58`. At `03:58`, her shoes stop dead.
  - *Expression:* Confident smile (`1.5–3.2s`) → eyes dart Frame-Right down pier road, brows dip `-5°` (`3.3–4.2s`).
  - *Eye Gaze:* `stopwatch -> pier_road_right (2x)`.
- **DIALOGUE & PROSODY:**
  - `SARI (VO)` | `Emotion: confident_warm_to_faint_doubt` | `Pace: 4.2 -> 3.5 syl/s` | `Anchor: Sari_Anchor.wav`
  - Line: `Biasanya belum empat menit… [PAUSE 0.25s] dia udah balik minjem pulpen.`
  - `SUB_TEXT:` `"Belum 4 menit…"` → `"dia udah balik minjem pulpen."`
- **AUDIO & SFX:**
  - *Foley:* Two sharp brass-relay clicks (`-8 dB`, `0.18s` apart) + bright water pour splash (`-12 dB`) + stopwatch ticking speeding gently (`100 -> 130 BPM`), dry single tick on `03:59`.
  - *Music State:* `DUCK` *(guitar pulls back `-16 dB -> -24 dB` at `03:56`)*.
  - *Pre-lap:* `L-CUT`: final red-tick chime spills `0.15s` into B04.
- **RETENTION CHECK:**
  - *Open Question (#L1):* `"It's at 03:59 — is he going to make it before 04:00?"`
  - *Loop State:* `ESCALATE`
  - *Muted Test (0% Vol):* **PASS** — copper plate click + water pour + stopwatch ticking to `03:59` + Sari's feet stopping dead.

---

### [B04 · 13.8–18.4 · 4.6s] · [ARC: CLIMAX PART 1 — THE COLD WALL]
- **CAMERA:** `MS Z-Axis Split (Sari L, Bima enters R->L)` | `Eye-Level (slight high 6° on Sari)` | `50mm eq` | `Locked tripod stillness (heightens cold distance)` | `Hard Cut on 04:01 RED`
- **LIGHTING:** `Clinical_Stranger_Cold` | `Key 6500K / Fill 7:1 Rembrandt` | `Rim: Pale Coastal Teal #84B8C8 (22%)` | `Shadow tint: #102432` | `Saturation -38% vs B02`
- **ACTING & BLOCKING:**
  - *Anticipation (`0.0–0.4s`):* Stopwatch HUD flips **`04:01` CRIMSON**. Bima walks in **R→L** (opposition vector) and stops **1.2 m short** of the bench.
  - *Action (`0.4–3.2s`):* Bima checks a small photo/note, looks up with polite stranger neutrality. Sari pops half-up smiling, holding out her **blue pen** — then **freezes mid-air** as his blank gaze lands on her.
  - *Expression:* Bima courteous zero-recognition neutral (**ZERO chibi `?` or sweat drop!**); Sari hopeful smile cracking into stunned stillness.
  - *Eye Gaze:* Bima `hand -> sari_forehead -> sari_eyes`; Sari `bima_eyes (locked)`.
  - *Micro-Pause:* `0.45s` chill pause between *"Permisi…"* and *"Mbak Sari, ya?"*.
- **DIALOGUE & PROSODY:**
  - `BIMA` | `Emotion: polite_stranger_detached` | `Pace: 3.3 syl/s` | `Anchor: Bima_Anchor.wav`
  - Line: `Permisi… [PAUSE 0.45s] Mbak Sari, ya?`
  - `SARI` | `Emotion: eager_hope_freezing_mid_word` | `Pace: 3.8 syl/s` | `Anchor: Sari_Anchor.wav`
  - Line: `Pulpen? Nih…`
  - `SUB_TEXT:` `"Permisi… Mbak Sari, ya?"` *(highlight: `Mbak` ice-blue)* → `"Pulpen? Nih…"`
- **AUDIO & SFX:**
  - *Foley:* Dry gravel footsteps stopping (`-18 dB`), faint 55 Hz coastal wind (`-30 dB`).
  - *Music State:* `DEAD_SILENCE` *(clean instant music cut on `04:01` — **NO record-scratch!** 150ms soft tail only)*.
  - *Pre-lap:* Phone tap *click* `-0.1s` into B05.
- **RETENTION CHECK:**
  - *Open Question (#L2):* `"He broke the 4-minute record and called her 'Mbak' — why did he come looking for her?"`
  - *Loop State:* `PIVOT (L1 broken → L2 opens)`
  - *Muted Test (0% Vol):* **PASS** — `04:01` red timer + abrupt cold teal lighting + 1.2 m gap + Sari freezing with offered blue pen.

---

### [B05 · 18.4–24.5 · 6.1s] · [ARC: CLIMAX PART 2 — HITCHCOCK DOLLY ZOOM & GUT PUNCH]
- **CAMERA:** `Z-Axis Over-Shoulder / Foreground Smartphone (R, Bokeh) -> MCU/CU Sari (L)` | `High 7° on Sari` | `Hitchcock Dolly Zoom: 42mm -> 68mm while dollying back (subject face scale locked!)` | `Hard Cut on Phone Tap`
- **LIGHTING:** `GutPunch_Isolation` | `Key 6600K / Fill 7:1 Rembrandt + Soft Cool-White Smartphone Glow on Foreground Hand` | `Eye catchlight dims 55% on Sari` | `Saturation -42%`
- **ACTING & BLOCKING:**
  - *Anticipation (`0.0–0.4s`):* Foreground-right Bima raises dark smartphone (lit waveform screen visible, slightly bokeh) and taps Play.
  - *Action (`0.4–4.0s`):* As pre-recorded voice memo plays, Hitchcock Dolly Zoom slowly warps background turquoise wall while locking Sari's face scale; Sari's shoulders drop 4 cm, lower eyelids swell with glistening tear rim, mouth parts softly.
  - *Action (`4.0–6.1s`):* Bima lowers phone slightly, tilts head gently with sincere polite confusion as he asks his final question.
  - *Expression:* Sari devastated quiet disbelief (**ZERO `O O`, ZERO `💔`, ZERO speed-lines!**); Bima genuinely puzzled polite stranger.
  - *Eye Gaze:* Sari `phone_screen (0.4–3.2s) -> bima_eyes (3.2–6.1s)`.
- **DIALOGUE & PROSODY:**
  - `BIMA (VOICE MEMO)` | `Emotion: quiet_resigned_broken` | `Pace: 3.4 syl/s` | `FX: phone_memo (350-3400Hz)` | `Anchor: Bima_Anchor.wav`
  - Line: `Rii, ini aku yang tadi pagi… [PAUSE 0.4s] kita putus, ya.`
  - `BIMA (LIVE)` | `Emotion: genuinely_confused_polite` | `Pace: 3.2 syl/s` | `Anchor: Bima_Anchor.wav`
  - Line: `Maaf… [PAUSE 0.35s] emang kita pacaran?`
  - `SUB_TEXT:` `🎙 "Ri, ini aku yang tadi pagi… kita putus, ya."` → `"Maaf… emang kita pacaran?"`
- **AUDIO & SFX:**
  - *Foley:* Smartphone tap click (`-14 dB`), subtle voice-memo speaker hiss (`-28 dB`), deep muted chest `SUB_DROP` 52 Hz (`-12 dB`) on *"kita putus, ya."*
  - *Music State:* `SUB_DROP -> DEAD_SILENCE` *(pure coastal wind `-31 dB` under *"emang kita pacaran?"*)*.
  - *Pre-lap:* Pen slip sound initiates at `24.4s`.
- **RETENTION CHECK:**
  - *Open Question (#L3):* `"HE pre-recorded a breakup memo BEFORE forgetting her?! Why?!"`
  - *Loop State:* `ESCALATE`
  - *Muted Test (0% Vol):* **PASS** — foreground glowing smartphone waveform + synced memo subtitle + Dolly Zoom + Sari's watery eyes + Bima's puzzled tilt.

---

### [B06 · 24.5–30.0 · 5.5s] · [ARC: PEREDAAN (24.5–27.4s) -> RISING RE-HOOK (27.4–30.0s)]
- **CAMERA:** `24.5–27.4s: Tight CU Sari (High 8°, 75mm shallow DOF) + Insert Pen Drop -> 27.4–30.0s: Sharp ECU Rack-Focus to Bima's Chest Pocket Envelope` | `Slow breathe -> Crisp Push-In on Clue` | `Hard Cut on Pen Clack`
- **LIGHTING:** `24.5–27.4s: GutPunch_Isolation (7:1 Cool Teal 6600K)` → `27.4–30.0s: Cliffhanger_Mystery (Warm Practical Amber Rim #F2B84B catches cream envelope against cool 6500K dusk)`
- **ACTING & BLOCKING:**
  - *Peredaan (`24.5–27.4s`):* **Full emotional exhale!** Sari's fingers unclench → blue pen drops onto weathered wooden bench (*clack-tink-roll*). Sari stays seated, breathing slowly, eyes glistening and downward, whispering softly.
  - *Rising Re-Hook (`27.4–30.0s`):* Cut to ECU of Bima turning away: his thumb accidentally shifts the cream envelope in his terracotta pocket, exposing bold red stamped text: **`JANGAN BUKA SEBELUM 17.00`**.
  - *Expression:* Sari quiet heartbreak vulnerability (dim catchlight, tiny blink); Bima unseen/out-of-frame above chest pocket (mystery).
  - *Eye Gaze:* Sari `dropped_pen_down`.
- **DIALOGUE & PROSODY:**
  - `SARI` | `Emotion: quiet_trembling_heartbreak` | `Pace: 3.2 syl/s` | `Anchor: Sari_Anchor.wav`
  - Line: `Aku nggak nyangka… [PAUSE 0.35s] dia beneran mau mutusin aku.`
  - `SUB_TEXT:` `"Aku nggak nyangka… dia beneran mau mutusin aku."` → End card (`27.6–30.0s`): `EP 01 · EMPAT MENIT` / `Kenapa Bima mutusin Sari? → EP 02`
- **AUDIO & SFX:**
  - *Foley:* Hollow wooden pen drop (`clack-tink-roll`, `-12 dB`), soft ocean wind (`-28 dB`), stiff paper envelope rustle (`-16 dB`) at `27.5s`.
  - *Music State:* `PEREDAAN (quiet solo cello sustained note -22 dB)` → `RISING SWELL` *(tense minor cello + heartbeat pulse building cleanly into hard cut at `30.0s`!)*.
- **RETENTION CHECK:**
  - *Open Question (#L4 — Episode 2 Conversion):* `"If he truly wanted to break up, why does his pocket envelope say 'JANGAN BUKA SEBELUM 17.00'?"`
  - *Loop State:* `OPEN_NEW_CLIFFHANGER (Ovsiankina Resumption Urge)`
  - *Muted Test (0% Vol):* **PASS** — blue pen dropping onto bench + watery eyes + legible red stamp `JANGAN BUKA SEBELUM 17.00` on envelope + clean `EP 01 → EP 02` badge.
