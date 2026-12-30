# RULES · Penulisan Cerita Serial Berkelanjutan Tanpa Plot Hole (Section B & Shared Universe)

**Status:** Aturan Wajib Studio (Berlaku untuk **Antigravity, GPT/Codex, dan Claude**)  
**Sumber Ilmiah & Praktisi:** Chakrabarty dkk., Tian dkk. (819 film), Ahuja dkk., Doshi & Hauser, Brewer & Lichtenstein (1981), Trabasso & van den Broek, Green & Brock (2000), Aristoteles (*Poetics*), Edgar Allan Poe, Anton Chekhov, Kurt Vonnegut, Trey Parker & Matt Stone (*South Park*).

---

## 1. Cakupan Pemakaian: Section A vs Section B (Shared Universe)

| Section Studio | Jenis Konten | Aturan Wajib dari Dokumen Ini | Peran Asep |
| :--- | :--- | :--- | :--- |
| **Section A — Komedi 1-Episode Tuntas** *(contoh: Asep Ep 1–2, Talangin Dulu Ya)* | 40–60 dtk, 1 episode langsung selesai + *seamless loop* | **Versi Ringan (3 poin wajib):** *(1)* *Chekhov's Gun* (properti awal wajib terpakai), *(2)* transisi *"karena itu / tetapi"*, *(3)* *ending* jelas 1 detik. | **Main Character** (mesin *views* & *share* cepat) |
| **Section B — Film Cerita Berkelanjutan (Serial 3–6 Episode)** *(Misteri / Drama / Thriller / Horor-Komedi)* | 45–60 dtk per episode × 5 episode → bisa digabung jadi **Film 4–5 Menit YouTube** | **WAJIB PENUH 100%** (Langkah 1 s/d 6 + `STORY-FACTS.json` + Audit 5 Jenis *Plot Hole* + Tes Subteks Dialog). | **Cameo / Karakter Sampingan** *(pemicu cross-traffic & Chekhov's Gun)* ATAU **Main Character** bila season bertema Asep |

```mermaid
flowchart LR
    A["SECTION A: Komedi 1-Episode (Asep)\nMesin Views & Followers Cepat"] -->|"Cameo 3-5 dtk /\nChekhov's Gun"| B["SECTION B: Serial 5 Episode\n(Misteri / Drama / Horor-Thriller)\nMesin Binge, Save & Debat Teori"]
    B -->|"Cross-Traffic\nPenonton Baru"| A
    B -->|"Gabung Ep 1-5\n(4-5 Menit)"| YT["YouTube Long-Form\n(RPM AdSense Lebih Tinggi)"]
```

---

## 2. Peta 4 Kelemahan Fatal AI dalam Menulis Cerita (Wajib Dikompensasi!)

| Kelemahan AI (Bukti Riset) | Angka Riset | Aturan Paksa Studio `CERITA-AI` |
| :--- | :--- | :--- |
| **1. Draf pertama klise & dangkal** | AI lulus `8,7–30%` tes kreativitas vs pro `84,7%` (*Chakrabarty dkk.*) | **DILARANG** memakai draf pertama; wajib revisi per aspek (plot → subteks → fakta). |
| **2. Klimaks datang terlalu awal & ketegangan rendah** | 819 film (*Tian dkk.*): rencana 3 titik akhir duluan menang `48,3%` vs `7,9%` | **WAJIB** kunci *Kesan Akhir + 3 Titik Akhir* sebelum menulis Episode 1. |
| **3. Dialog "terlalu menjelaskan" (nol subteks)** | AI lulus subteks hanya `2,8–11,1%` vs pro `88,9%` (*Chakrabarty dkk.*) | **DILARANG** tokoh menjelaskan perasaannya langsung; tunjukkan lewat gestur 3D & jawaban menghindar. |
| **4. Kontinuitas & *plot hole* memburuk saat revisi** | Kesalahan naik `0,14 → 0,27` (*Ahuja dkk.*); >1.200 kata AI sekadar menebak | **WAJIB** kunci `STORY-FACTS.json` + audit manual 5 jenis *plot hole* bersama user. |
| **5. Ide AI terasa seragam/generik** | 293 penulis (*Doshi & Hauser*) | Minta 3 opsi konsep, lalu **wajib masukkan 1 detail tempat/pengalaman nyata Indonesia** dari user. |

---

## 3. Alur Kerja Wajib 5 Tahap (Pipeline Anti-Plot-Hole untuk Semua AI)

> **HARD GATE:** AI **DILARANG KERAS** menulis naskah dialog Episode 1 sebelum **Tahap 1, 2, dan 3** disetujui user dan ditulis ke `STORY-BIBLE.md` + `STORY-FACTS.json`!

```mermaid
flowchart TD
    S1["TAHAP 1: KUNCI AKHIR DULU\n- 1 Kesan Akhir (emosi)\n- Kejadian Terakhir (siapa berbuat apa)\n- Premis 1 Kalimat"] --> S2
    S2["TAHAP 2: PETA TOKOH & 5 TITIK BALIK\n- 1 Peristiwa Masa Lalu Pengikat (maks 3-4 tokoh)\n- Tabel Diinginkan / Disembunyikan / Perubahan\n- 5 Titik Balik tersambung KARENA ITU / TETAPI"] --> S3
    S3["TAHAP 3: KUNCI STORY-FACTS.json\n- Umur, waktu, lokasi, properti Chekhov\n- Matriks Pengetahuan (siapa tahu apa tiap Ep)"] --> S4
    S4["TAHAP 4: TULIS PER EPISODE (45-60 dtk)\n- Mini-Payoff + Re-Hook tiap episode\n- Aturan Ketegangan (penonton tahu bahaya duluan)\n- Poles Subteks Dialog (ramah TTS: nol ... / ALL-CAPS)"] --> S5
    S5["TAHAP 5: AUDIT 5 PLOT HOLE & GERBANG CERITA\n- Bandingkan naskah vs STORY-FACTS.json\n- User cek detail nyata + lolos 9-Poin Checklist"] --> V5["MASUK WORKFLOW V5 PRODUKSI 3D\n(Master-Rigs + Multi-Shot + Kamera Organik + Whisper QC)"]
```

---

## 4. Grafik Struktur Season 5 Episode (Adaptasi Video Vertikal 9:16)

Untuk video vertikal 45–60 detik, **5 Titik Balik** dipetakan ke **1 Season (5 Episode)** — dan **SETIAP episode wajib menyelesaikan 1 konflik kecil (*Mini-Payoff*) sekaligus membuka 1 ancaman/pertanyaan baru (*Re-Hook*)** agar penonton tidak merasa "digantung kosong" (riset *Brewer & Lichtenstein*: cerita tanpa penyelesaian nilainya anjlok dari `4,85` ke `2,75`).

```text
KETEGANGAN (1-10)
10 |                                                  * [Ep 5: KLIMAKS + KESAN AKHIR]
 9 |                                         * [Ep 4: KEMUNDURAN BESAR]
 8 |                                        / \      / \
 7 |                              * [Ep 3] /   \    /   \__ [Resolusi / Loop Semesta]
 6 |                             / \      /     \__/
 5 |                  * [Ep 2]  /   \____/    (Lembah Putus Asa)
 4 |                 / \       /
 3 |      * [Ep 1]  /   \_____/
 2 |     / \_______/
 1 +----+----------+----------+----------+----------+---------------------> EPISODE
       Ep 1       Ep 2       Ep 3       Ep 4       Ep 5
     Peluang   Perubahan   Tak Bisa   Kemunduran  Klimaks
               Rencana      Mundur      Besar     Tuntas
```

### Aturan Sambungan Wajib (*Parker & Stone Rule*)
```mermaid
flowchart LR
    E1["Ep 1: PELUANG\n+ Mini-Payoff #1"] -->|"KARENA ITU / TETAPI\n(Dilarang 'LALU'!)"| E2["Ep 2: PERUBAHAN RENCANA\n+ Mini-Payoff #2"]
    E2 -->|"KARENA ITU / TETAPI"| E3["Ep 3: TIDAK BISA MUNDUR\n+ Mini-Payoff #3"]
    E3 -->|"KARENA ITU / TETAPI"| E4["Ep 4: KEMUNDURAN BESAR\n+ Rahasia Terbongkar"]
    E4 -->|"TETAPI (Aksi Tokoh,\nBukan Kebetulan!)"| E5["Ep 5: KLIMAKS\n+ Semua Pistol Chekhov Ditembakkan"]
```

---

## 5. Template Terstruktur Wajib (AI-Readable Spec)

Setiap serial baru di `Episodes/<Nama-Serial>/` WAJIB memiliki 2 file ini sebelum masuk produksi 3D:

### A. `STORY-BIBLE.md` (Rencana Induk Season)
1. **Kesan Akhir:** `[1 kata perasaan, mis: lega / merinding / haru / puas]`
2. **Kejadian Terakhir:** `[apa yang terjadi di detik akhir Ep 5 & siapa yang menyebabkannya]`
3. **Premis:** `Ketika [kejadian awal], [tokoh utama] harus [tujuan], tetapi [penghalang], dan jika gagal [akibat].`
4. **Satu Peristiwa Masa Lalu Pengikat Semua Tokoh:** `[1 kejadian spesifik yang menghubungkan semua 3-4 tokoh]`
5. **Peta Hubungan Tokoh (Grafik + Tabel):**

```mermaid
flowchart TD
    PAST["PERISTIWA MASA LALU\n(Pengikat Semua Tokoh)"]
    T1["TOKOH UTAMA\n(Master Rig #1)"]
    T2["SEKUTU / BERBOHONG\n(Master Rig #2)"]
    T3["ANTAGONIS\n(Master Rig #3)"]
    CAM["CAMEO / ASEP\n(Master_Asep.blend — Opsional)"]

    PAST --- T1
    PAST --- T2
    PAST --- T3
    T2 -->|"Diinginkan / Rahasia"| T1
    T3 -->|"Konflik / Kepentingan"| T1
    CAM -.->|"Saksi / Pemegang Benda Chekhov"| T1
```

| Pasangan Tokoh | Yang Diinginkan | Yang Disembunyikan | Perubahan Hubungan (Ep 1 → Ep 5) |
| :--- | :--- | :--- | :--- |
| `[Tokoh B → Tokoh A]` | `[tujuan kecil/besar]` | `[rahasia]` | `[awal → pecah → akhir]` |
| `[Antagonis → Tokoh A]` | `[tujuan]` | `[rahasia]` | `[ramah → lawan]` |

> **Tes Aristoteles:** Jika 1 tokoh atau 1 adegan dihapus dan cerita tidak terganggu → **HAPUS tokoh/adegan tersebut!** Maksimal **3–4 tokoh inti** per season agar hemat *Master Rig 3D*.

### B. `STORY-FACTS.json` (Kontrak Anti-Plot-Hole Lintas Episode)
```json
{
  "series_title": "Nama Serial (Section B)",
  "ending_emotion": "lega",
  "final_event": "Kejadian penutup Ep 5",
  "shared_universe_cameo": {
    "character": "Asep",
    "episode": "E02",
    "chekhov_role": "Tidur di sudut lokasi sambil memegang/melihat barang bukti X"
  },
  "characters": [
    {
      "id": "tokoh_utama",
      "age": 24,
      "master_rig": "Master_TokohA.blend",
      "wants": "...",
      "secret": "...",
      "voice_anchor": "studio_tokoh_a.wav"
    }
  ],
  "chekhov_props": [
    {
      "prop_id": "prop_bukti_01",
      "introduced_in": "E01",
      "visual_safe_zone": "Y < 1280 px (tidak tertutup subtitel!)",
      "paid_off_in": "E05"
    }
  ],
  "knowledge_matrix": {
    "E01": { "audience_knows": ["Bahaya X (Ketegangan!)"], "tokoh_utama_knows": ["..."], "sekutu_knows": ["..."] },
    "E02": { "audience_knows": ["..."], "tokoh_utama_knows": ["..."], "sekutu_knows": ["..."] }
  }
}
```

---

## 6. Teknik Wajib Penulisan Adegan & Dialog (Ketegangan + Subteks)

1. **Prioritaskan *Ketegangan* daripada *Kejutan Kosong* (Brewer & Lichtenstein):**
   - **Ketegangan (`4,85/5`):** Perlihatkan bahayanya ke kamera/penonton **lebih dulu** sebelum tokoh utama menyadarinya (mis. penonton melihat antagonis diam-diam memotret buku bukti saat tokoh utama sedang berbalik!).
   - **Rasa Ingin Tahu:** Tunjukkan ada yang disembunyikan (tokoh menjawab terlalu cepat, mengelap meja yang sudah bersih, menyembunyikan tangan).
   - **Kejutan yang Adil:** Jika menyembunyikan *twist*, wajib tanam minimal **2 petunjuk visual nyata** di episode sebelumnya agar penonton yang *rewatch* berkata *"OH PANTESAN!"*.
2. **Aturan Anti-Eksposisi / Wajib Subteks Dialog:**
   - ❌ **DILARANG:** *"Aku bohong soal rekaman itu karena takut kamu membenci ibuku."*
   - ✅ **WAJIB:** *"Rekaman apa?"* (memotong sebelum kalimat selesai, tangan mengelap meja yang sudah bersih) *"Barang itu sudah rusak. Buang saja."*
   - Tetap patuhi **`RULES-SUARA-VOXCPM2.md`**: **0% `...`** dan **0% kata ALL-CAPS** pada teks input TTS; jeda canggung ditulis sebagai jeda hening nyata (`0.35s`) di timeline audio!

---

## 7. Audit Wajib 5 Jenis *Plot Hole* + Daftar Periksa 9 Poin (Sebelum Render!)

Sebelum mengonversi naskah serial menjadi `beat_contract` & render 3D, jalankan audit **5 Jenis *Plot Hole* (*Ahuja dkk.*)** secara terpisah (bandingkan naskah vs `STORY-FACTS.json`, kutip kontradiksi dulu tanpa langsung mengubah!):

| # | Jenis *Plot Hole* | Pertanyaan Audit Wajib |
| :-: | :--- | :--- |
| **1** | **Kesalahan Kontinuitas** | Apakah ada umur, waktu, lokasi, pakaian, atau pengetahuan tokoh yang bertentangan dengan `STORY-FACTS.json` / episode sebelumnya? |
| **2** | **Tindakan di Luar Watak** | Apakah alasan tokoh berbohong/berkhianat/mengalah sudah terlihat motivasinya? |
| **3** | **Kesalahan Fakta Nyata** | Apakah cara kerja benda/lokasi nyata di Indonesia masuk akal secara logika dunia nyata? |
| **4** | **Kejadian Mustahil** | Apakah ada pelanggaran aturan dunia cerita atau *deus ex machina* (bantuan ajaib tiba-tiba)? |
| **5** | **Alur & Pistol Chekhov Tak Selesai** | Apakah setiap properti yang disorot sudah terpakai? Apakah semua pertanyaan inti terjawab di Ep 5? |

### Gerbang 9 Poin (Wajib `9/9` Lulus — Termasuk Cek Manusia!)
- [ ] Akhir cerita & kesan akhir sudah dikunci sebelum menulis Episode 1.
- [ ] Setiap tokoh menginginkan sesuatu (0 tokoh figuran kosong demi plot).
- [ ] Lulus Tes Aristoteles (tidak ada tokoh/adegan yang bisa dihapus tanpa merusak plot).
- [ ] Semua episode & adegan tersambung dengan **"karena itu"** atau **"tetapi"** (0% *"lalu"*).
- [ ] *Kemunduran besar* (Ep 4) & *Klimaks* (Ep 5) berada di paruh akhir, bukan dihabiskan di Ep 1–2.
- [ ] Penyelesaian klimaks lahir dari **tindakan/pilihan tokoh**, bukan kebetulan tiba-tiba.
- [ ] Seluruh 5 jenis *plot hole* + *Chekhov's Gun* sudah diaudit terhadap `STORY-FACTS.json` (oleh AI **DAN** dicek ulang oleh user!).
- [ ] Minimal ada **1 detail pengalaman/tempat nyata Indonesia** dari user (anti-generik AI).
- [ ] Minimal 1 kali pembacaan janggal (*Green & Brock test*: tandai bagian yang terasa kaku/tak masuk akal lalu perbaiki sebelum masuk produksi 3D).

---

## 8. Gerbang Sutradara Wajib: Audit 5 Persona Penonton TikTok + *Cascading Dopamine Loop*

Lolos bebas *plot hole* saja **BELUM CUKUP** untuk FYP! Sebelum sebuah naskah (`Naskah-P01..P10.md`) diizinkan masuk render 3D, Sutradara (AI Orchestrator) WAJIB menguji setiap baris naskah melewati **Panel 5 Persona Penonton Nyata** berikut:

| # | Nama Persona | Posisi & Psikologi Saat Nonton | Pertanyaan Uji Mati-Hidup Naskah |
| :-: | :--- | :--- | :--- |
| **P1** | **Si Scroller Jam 1 Malam (*Cold FYP Nyasar*)** | Baru pertama kali ketemu video kita di **Part 2 / Part 3 / Part 4** dalam kondisi setengah ngantuk (`0%` konteks Part 1). | Apakah **6 detik pertama (`L01`)** langsung menyebut *siapa lawan siapa & apa kejahatannya* tanpa kata ganti kabur seperti *"malam itu"* atau *"dia"*? |
| **P2** | **Si Awam Anti-Jargon (*Anak 19 Tahun Rebahan*)** | Cuma dengar audio 1 kali sambil lihat visual; alergi istilah buku hukum/pajak berbelit. | Apakah semua istilah abstrak (*"harta pribadi"*, *"lampiran sekutu pengurus"*, *"jaminan bebas sengketa"*) sudah diterjemahkan ke wujud konkret sehari-hari (*"rumah & mobil pribadinya"*, *"aturan utang di halaman keempat"*)? |
| **P3** | **Si Detektif Komentar (*Netizen Kritis +62*)** | Hobi cari celah waktu & kebetulan sinetron di kolom komentar (*"Lah kapan dia cek CCTV?"*, *"Ngapain tukang kopi rekam awan sebulan?"*). | Apakah semua jam kejadian & alasan adanya bukti 100% masuk akal di budaya nyata Indonesia (mis. HP bekas dicolok di tiang warung buat jagain tabung gas & galon)? |
| **P4** | **Si Dopamine Skipper (*Aturan 15–20 Detik*)** | Jempol siap *swipe up* begitu cerita terasa lurus atau ketebak selama >15 detik. | Apakah setiap **15–20 detik** punya **Cascading 4-Step Loop** (*1. Stakes → 2. Big Question → 3. Head Fake [Ekspektasi A belok ke B] → 4. Re-Hook < 2 detik*)? Minimal **3–4 Head Fake** dalam 1 video 65–75 detik! |
| **P5** | **Si Pencari Katarsis Keluarga (*Binge & Share*)** | Nonton sampai habis dan *share* ke grup WA/teman kalau dadanya ikut panas melihat ketidakadilan dekat di kehidupan nyata. | Apakah luka emosionalnya tetap terasa manusiawi (belum 40 hari ayah wafat, sepupu bermuka dua bawa bubur, montir tua 22 tahun dipecat tanpa pesangon), bukan sekadar hitung-hitungan angka dingin? |
