# Look-Dev Visual & Audisi Suara · `01R · Empat Menit`

---

## 1. Gaya Karakter: **Coastal Designer-Vinyl 3D** (Anti-Kotak / Otentik)

Terinspirasi skala kolektibel **Pop Mart / Nendoroid × Stop-Motion Clay-Vinyl** — kepala oval-pir organik tanpa sudut kotak, hidung kancing, mata cekung mengilap dengan pantulan ganda (*dual catchlights*), tekstur kain katun matte vs kulit vinil satin, dan tangan mitten + ibu jari anti-clipping.

### A. Character Sheet — Sari (24) & Bima (25)
![Coastal Designer-Vinyl 3D — Sari & Bima Character Sheet](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/empat_menit_character_sheet_mitten_hands_1798494213759.jpg)

- **File permanen**: [LookDev-DesignerVinyl-Turnaround.png](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Visual/LookDev-DesignerVinyl-Turnaround.png)
- **Sari (kiri)**: kemeja nila katun matte + tambalan jingga terbakar di bahu kanan, kuncir kuda rendah, stopwatch perak, ekspresi jahil menggoda (*teasing grin*) & berkaca-kaca patah hati (*heartbreak*).
- **Bima (kanan)**: kemeja terakota lengan digulung + ujung amplop krem di saku dada, rambut ikal berantakan, tahi lalat kecil dekat alis kiri, ekspresi senyum hangat & tatapan sopan orang asing (*puzzled stranger*).

### B. Kontras Sinematografi & Pencahayaan 9:16 — Pagi Komedi vs Patah Hati
![9:16 Lighting Split — Morning Kiosk 2.5:1 vs Heartbreak Bench 7:1](/Users/gung/.gemini/antigravity/brain/44324ede-ab0e-4b18-8a14-ec50abb4e5d5/pulau_lamat_lookdev_split_v2_1798494233127.jpg)

- **File permanen**: [LookDev-DesignerVinyl-Keyframes.png](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Visual/LookDev-DesignerVinyl-Keyframes.png)
- **Kiri (Beat Komedi Pagi · rasio Key:Fill 2.5:1)**: sinar matahari pagi keemasan, kayu loket toska lapuk, latar teras garam putih menyilaukan, partikel debu garam halus, nada hangat akrab.
- **Kanan (Beat Patah Hati · rasio Key:Fill 7:1 Rembrandt)**: bayangan biru-toska pesisir dingin, staging sumbu-Z (Bima & ponsel out-of-focus di latar depan kanan, Sari terisolasi di bangku latar tengah), ekspresi mata basah tanpa efek kartun tempelan.

---

## 2. Audisi Suara Lokal: **`mlx-community/VoxCPM2-4bit`** (48 kHz · Native Indonesia · Gratis/Lokal)

Dijalankan 100% lokal di Apple M5 Metal dalam venv terisolasi `.venv-voxcpm` di bawah penjagaan RAM `render_guard.py`.

| Metrik Resource | Hasil Aktual | Batas Aturan |
| :--- | :--- | :--- |
| Peak Unified RAM (`group_peak_mib`) | **2.50 – 2.57 GiB** | ≤ 6.0 GiB (dari 24 GB) |
| Sisa Disk Minimum | **82.4 GiB** | ≥ 15.0 GiB |
| Kecepatan Render (setelah model di-cache) | **0.78× – 0.81× realtime** (lebih cepat dari durasi audio!) | — |
| Proses Tertinggal (Orphan) | **0** | 0 |

### Sampel Audio 48 kHz (Klik untuk Putar di Finder/QuickTime)

1. **Sari — Patah Hati (Lirih & Rentan)** · 3.68 detik  
   [02_Sari_Heartbreak_VoxCPM2.wav](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/Audition-VoxCPM2/02_Sari_Heartbreak_VoxCPM2.wav)  
   > *"Aku nggak nyangka… dia beneran mau mutusin aku."*  
   - **Audit jujur**: **Sangat bagus.** Pelafalan Indonesia 100% alami tanpa aksen asing, ada jeda napas halus sebelum kalimat kedua, terdengar seperti aktris sulih suara sungguhan (jauh melampaui `edge-tts`).

2. **Bima — Hangat & Akrab** · 5.28 detik  
   [03_Bima_Warm_VoxCPM2.wav](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/Audition-VoxCPM2/03_Bima_Warm_VoxCPM2.wav)  
   > *"Empat menit lah, rekor tuh! Tapi Ri… kalau hari ini aku nggak nyamperin, naik bus duluan ya."*  
   - **Audit jujur**: **Sangat natural.** Intonasi santai anak muda Indonesia, kata *"Ri"* diucapkan mulus (nol bug *"R.I."*), perubahan nada dari bercanda ke pesan tulus terasa organik.

3. **Sari — Bercanda / Menggoda (Voice Design langsung)** · 4.16 detik  
   [01_Sari_Playful_VoxCPM2.wav](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/Audition-VoxCPM2/01_Sari_Playful_VoxCPM2.wav)  
   > *"Ayo tebak, habis lupa, berapa lama kamu naksir aku lagi?"*  
   - **Audit jujur**: Pelafalan & energi sangat hidup, **tetapi** pembukaan *"Ayo tebak, habis lupa"* terlalu keras/teriak (peak 0.994) dan warna suaranya berbeda dari klip #1 karena tanpa `ref_audio`.

4. **Sari — Bercanda dengan Kunci Identitas Suara (`ref_audio` dari #1 + `instruct`)** · 4.32 detik  
   [01b_Sari_Playful_SameVoice_VoxCPM2.wav](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/Audition-VoxCPM2/01b_Sari_Playful_SameVoice_VoxCPM2.wav)  
   > *"Ayo tebak, habis lupa, berapa lama kamu naksir aku lagi?"*  
   - **Audit jujur**: **Terbukti bisa mengunci warna suara Sari 100% sama!** Tidak teriak lagi, sangat lembut dan alami. Karena referensi yang dipakai tadi adalah klip sedih, nadanya ikut sedikit lembut/sendu — untuk produksi penuh nanti, kita cukup buat **1 klip jangkar netral-hangat** per karakter (`Sari_Anchor.wav` & `Bima_Anchor.wav`), lalu `instruct` mengarahkan emosinya naik (jahil/ceria) maupun turun (patah hati/berbisik) dengan identitas suara yang tetap terkunci.

- Folder semua sampel & skrip: [Audition-VoxCPM2](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/Audition-VoxCPM2) · [audition_voxcpm2.py](file:///Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/01R-Empat-Menit/Audio/audition_voxcpm2.py)
