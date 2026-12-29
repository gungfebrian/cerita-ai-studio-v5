# BEDAH SINEMATOGRAFI & GERAK KAMERA REFERENSI (`@rinslystories`) — TEMPO & KAMERA SAJA (ANTI PLEK KETIPLEK)

**Referensi dianalisis:**
1. `DhgrJSAxRmA` (*"The Superhero Mafia"*, `36.812 likes`, `176,7 dtk`, `30 fps`)
2. `Dgqcg4dR1-b` (*"Captain Instant in Time Pt. 1"*, `83.663 likes`, `178,9 dtk`, `30 fps`)

> **Kepatuhan Aturan Anti Plek Ketiplek (`RULES-VISUAL-3D-SINEMA.md` Bagian 6):** Dokumen ini HANYA mengekstrak **fisika kamera, kurva easing, *handheld bobbing*, *parallax*, dan ritme potong**. DILARANG meniru karakter, dunia superhero/Roblox, kostum, maupun plot aslinya.

---

## 7 Rahasia Kenapa Kamera Mereka Terasa Sangat Natural, Hidup & Sinematik

### 1. Nol Kamera Mati (*Zero Dead-Static Frames* — 2-Layer Handheld Breathing)
Bahkan saat karakter hanya berdiri bicara lurus ke kamera (`00:08–00:10`, `00:13–00:14.5`), kamera **TIDAK PERNAH 100% diam**. Selalu ada kombinasi:
- **Slow Push-In / Micro-Truck** konstan (`0,08–0,25 m` per shot), ditambah
- **2 Lapisan *Handheld Breathing / Bobbing***:
  - *Low-frequency shoulder breathing:* frekuensi `0,25–0,45 Hz` (periode `~55–95 frame @24fps`), amplitudo vertikal `Z ±1,2–2,5 cm`, *roll* `±0,4°–0,8°`, *pitch* `±0,3°–0,6°`.
  - *High-frequency micro-tremor:* frekuensi `1,5–2,5 Hz` (periode `~10–16 frame`), amplitudo sangat halus `±0,3 cm`, rotasi `±0,12°`.
- **Implementasi Blender:** Pakai *Camera Rig Empty* + 2 *F-Curve Noise Modifiers* (skala besar + skala kecil) pada `location` & `rotation_euler`, atau fungsi sinus + Perlin deterministik per frame!

### 2. Kurva Gerak *Exponential Ease-Out* ("Snap-and-Settle" — Dilarang Linear!)
Pada *crash-zoom* wajah (`00:10.0–00:11.5`), *crowd zoom* (`00:05.0`), dan *whip-pan* ke pesawat (`00:16.0–00:17.5`):
- Kamera melesat cepat di **25–35% awal gerakan**, lalu melambat sangat lembut (*settle*) di **65–75% sisanya** — terkadang dengan **overshoot 3–6%** lalu balik halus (kurva *Cubic/Quartic Ease-Out* atau *Back-Out*), meniru inersia bahu kameramen sungguhan!

### 3. *Impact Camera Shake* Berpeluruhan Eksponensial (*Exponential Decay*)
Saat tumbukan berat (mendarat di kawah `00:00.5`, mobil melayang/meledak):
- Tepat di frame tumbukan (`t = 0`), kamera disepak dengan lonjakan `Z` + *dutch roll* `±4°–6°`, lalu langsung meluruh menurut `amp * exp(-8.0 * dt) * sin(45.0 * dt)` dalam **`0,35–0,55 detik`**, kembali mulus ke *handheld breathing* biasa.

### 4. *Foreground Parallax Framing* + *Lateral Truck* (Ilusi 3D Seketika)
Di hampir setiap shot, ada **1 objek dekat lensa (*foreground blocker*)**: bibir kawah salju (`00:01.5`), bahu karakter lain (*Over-the-Shoulder*), kap mobil di tepi kiri, dinding bata di tepi kanan, atau tiang lampu yang melintas di depan kamera.
- Ketika kamera digeser pelan ke samping (**lateral truck 10–30 cm**), objek *foreground* bergeser jauh lebih cepat daripada latar belakang → langsung menciptakan **kedalaman 3D (*parallax*)** nyata!

### 5. *Dutch-Angle* Dinamis (`±5°–14°`) & Kontras *Focal Length* (`24 mm ↔ 85 mm`)
- **Establishing / Aksi Skala Besar:** *Low-angle* `22–28 mm` (mendongak dari tanah/kawah).
- **Dialog / Reaksi Emosi:** *Shot / Reverse-Shot* klasik `45–65 mm` + *Dutch tilt* ringan `4°–8°` saat tegang.
- **Momen Klimaks / Niat Jahat / Kaget:** *Crash-zoom* cepat ke `75–85 mm` tepat di mata + kilau/ekspresi berubah tajam (*snap*).

### 6. Ritme Potong Ketat (`0,6–2,2 detik/shot` — Terukur via `ffmpeg`)
- **Montase aksi / penjelasan cepat:** `0,5–0,9 detik/shot`.
- **Dialog / reaksi dramatis:** `1,2–2,4 detik/shot`.
- Hampir **tidak pernah menahan 1 sudut kamera lebih dari 3 detik** tanpa *cut* atau *crash-zoom*!

### 7. *Micro-Acting* & *Pop-In* Subtitel 1 Kata
- Ekspresi wajah berganti **tepat di *beat* kata kunci** (mis. mata bulat kaget `O_O` → menyipit curiga `>_<`) disertai *head-bob* lembut mengikuti intonasi bicara.
- Subtitel tampil **1 kata besar ber-outline tebal per *beat* suara** (memanfaatkan presisi *word-level timestamp* — cocok 100% dengan pipeline `whisper_qc_and_words.py` kita!).
