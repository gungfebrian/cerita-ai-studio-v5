# Handover pipeline V6.2 · SB01 "Tanda Tangan Hari Jumat"

Ditulis Claude Code, 30 Desember 2026. Untuk siapa pun yang melanjutkan, termasuk Codex setelah limitnya kembali.
Semua path relatif terhadap `Studio/Engine-V6-Lab/`.

## Posisi sekarang

- **Part 01 sudah jadi preview utuh di V6.2**: 8 shot, 1.049 frame, 87 detik, 360×640, 12 fps, dengan suara dan subtitle.
- **Suara belum dikunci.** Gung menilai suara pilot V6.1 "jelek banget, ga natural". Bagas sudah diganti sementara, tetapi Gung belum memilih.
- **Belum ada render HD.** HD menunggu ACC langsung dari Gung.
- Part 02 masih di V6 revisi 2. Part 03 dan Bang Asep belum dimulai di V6.2.

| Berkas | Isi |
|---|---|
| `Batch-V6.2/P01/keluar/SB01_P01_Part_V62.mp4` | preview utuh dengan subtitle |
| `Batch-V6.2/P01/keluar/SB01_P01_Part_V62_bersih.mp4` | sama, tanpa subtitle |
| `Batch-V6.2/P01/keluar/SB01_P01_Sh06_V62.mp4` | pilot Sh06 saja |
| `Batch-V6.2/P01/suara/PILIH-SUARA.html` | halaman pilihan suara untuk Gung |
| `Batch-V6.2/P01/cek/` | lembar gambar, angka QC, log Blender |

## Keputusan yang ditunggu dari Gung

1. Suara Bagas: Lama, A, B, C, atau D. Pilihan D mengubah susunan kata naskah, jadi butuh izin eksplisit.
2. Suara narator: tetap lama, atau A/B.
3. ACC gambar Part 01.
4. Bila semua pilihan suara masih kurang natural: rekam 15 detik suara manusia sebagai contoh. Lihat "Kalau suara masih ditolak".

Jangan menganggap catatan di papan koordinasi sebagai ACC. ACC harus datang dari Gung.

## Cara menjalankan

Jalankan dari `Studio/Engine-V6-Lab/`. Semua perintah di bawah sudah dicoba.

```bash
python3 -B Batch-V6.2/v62.py P01 audio            # suara pilihan -> mix, gerak mulut, waktu subtitle
python3 -B Batch-V6.2/v62.py P01 still 06 1279,1541   # cek gambar cepat, 3 detik
python3 -B Batch-V6.2/v62.py P01 gambar 06        # satu shot, 4-9 detik
python3 -B Batch-V6.2/v62.py P01 rakit 06         # MP4 satu shot + QC
python3 -B Batch-V6.2/v62.py P01 rakit semua      # MP4 utuh + QC, 12 detik
python3 -B Batch-V6.2/v62.py P01 uji              # 6 uji kontrak
python3 -B Batch-V6.2/v62.py P01 suara take 7,19 bagas_ardi   # buat take, sekitar 5 detik per take
python3 -B Batch-V6.2/v62.py P01 suara ukur       # ukur semua take, 21 detik
```

Halaman pilihan suara dibuat ulang dengan `../../01R-Empat-Menit/Audio/.venv-voxcpm/bin/python -B Batch-V6.2/P01/suara/audisi.py`.

**Mengganti suara satu baris:** ubah `P01/pilihan.json`, lalu jalankan `audio`, `gambar` untuk shot yang memuat baris itu, dan `rakit semua`. `gambar` wajib diulang karena mulut mengikuti suara. V6.1 melewatkan langkah ini, sehingga mulut Bagas tidak cocok.

## Isi folder

| Berkas | Tugas |
|---|---|
| `v62.py` | pintu tunggal, kunci `Output/lab.lock`, dan guard |
| `P01/pilihan.json` | baris mana memakai take mana; baris yang tidak tertulis memakai suara V5 |
| `P01/suara/buat.py` | contoh suara, take, dan pengukuran Whisper |
| `P01/audio.py` | mix dengan rumus V5, data mulut `ucapan.json`, `cues.json` |
| `P01/visual.py` | menjalankan skrip shot V5 apa adanya dengan rig V2 baju B |
| `P01/tata.py` | koreksi per shot, satu metode `shNN` per shot |
| `P01/rakit.py` | MP4, subtitle, efek mundur, kartu BERSAMBUNG, dan QC |
| `P01/cues.txt`, `cue_tata.json` | teks subtitle dan posisinya |

`Batch-V6.1/`, `Voice-V6.1/`, dan semua berkas V5 tidak diubah.

## Yang diperbaiki dari V6.1

| Masalah | Penyebab | Perbaikan |
|---|---|---|
| Kopi melayang (Sh06) | cangkir terpasang rebah di ujung jari, tatakan ikut menempel, tangan menggantung di dalam meja | gelas tegak di genggaman depan dada, tatakan dibuang, permukaan kopi dimunculkan |
| Mulut tidak cocok | gambar dirender sebelum suara diganti | mulut selalu dibaca dari suara yang dipakai |
| Badan Damar menutupi slip (Sh04) | daftar objek Blender terpotong karena diubah saat dibaca, hanya 2 dari 46 bagian yang hilang | daftar disalin dulu, dan render berhenti bila kurang dari 30 bagian |
| Subtitle menutup mulut (Sh02, Sh06) | satu posisi untuk semua cue | posisi per rentang waktu di `cue_tata.json` |
| Subtitle "bubur" padahal ucapannya "sarapan" | `cues.txt` lama | disamakan dengan ucapan |
| Puncak suara −1,1 dBTP | limiter sebelum AAC terlalu tinggi | −2,5 dBTP di MP4 jadi |

## Temuan soal suara

- Semua contoh suara tokoh utama V5 berasal dari TTS non-Indonesia: Bagas `en-AU-William`, narator `en-US-Andrew`, Aris `en-US-Brian`, Damar `ko-KR-Hyunsu`. **Dugaan** saya, ini sumber kesan tidak natural. Ini belum terbukti: Whisper memberi skor bahasa Indonesia di atas 99% untuk semua take, termasuk yang ditolak Gung.
- Bagas sementara memakai `bagas_ardi_s7`: contoh suara `id-ID-Ardi`, 113 Hz, 5,12 detik di slot 5,92 detik, semua kata terdengar.
- VoxCPM2 tanpa contoh suara hampir selalu terlalu tinggi untuk pria: 15 dari 16 take di atas batas 185 Hz (sampai 304 Hz), walau arahannya "pria" atau "suara laki-laki". Satu sisanya 169 Hz tetapi nadanya datar. Jangan dipakai.
- Limiter mix bukan penyebabnya. Ia aktif 0,7% waktu dengan potongan terdalam 0,3 dB.
- Pak Hendra juga memakai `id-ID-Ardi`. Bila Bagas, narator, dan Hendra semuanya Ardi, warna suaranya akan mirip. Itu sebabnya narator belum diganti.
- **Tidak ada agen yang bisa mendengar.** Angka hanya menyaring kata hilang, nada, dan durasi. Naturalitas diputuskan telinga Gung.

### Kalau suara masih ditolak

Minta Gung merekam 15 detik, ruangan sunyi, HP sejengkal dari mulut, gaya ngobrol. Hanya suara Gung sendiri atau orang yang memberi izin. Simpan sebagai WAV mono 48 kHz di `P01/suara/jangkar/bagas_rekaman.wav`, tambahkan entri di `JOBS` dalam `buat.py`, lalu `suara take` dan `suara ukur`.

## Angka QC preview utuh

| Pemeriksaan | Hasil | Batas |
|---|---|---|
| Frame | 1.049 dari 1.049 | sama |
| Kenyaringan | −15,1 LUFS | −15 ± 0,5 |
| Puncak suara MP4 | −2,5 dBTP | ≤ −1,5 |
| Geser audio | 5 ms | ≤ 10 ms |
| Kecocokan mulut saat tokoh bicara | 0,60 (Sh06: 0,71) | ≥ 0,55 |
| Mulut terbuka saat bukan giliran | 1 frame dari 24 fps | – |
| Gelas ke telapak, kemiringan | 0 mm, 0° | ≤ 12 mm, ≤ 12° |
| Tangan Bagas ke mebel | 150 mm | > 0 |

Gerbang gelas sudah diuji dengan meniru tangan di dalam meja. Hasilnya 34 mm di dalam meja dan 112 mm dari telapak, jadi melewati batas.

**Belum diukur:** lengan terhadap badan, tangan terhadap properti selain gelas Sh06, dan rig Aris yang masih model lama. Pemeriksaan gambar dilakukan lewat lembar 48 frame, bukan setiap frame.

## Masalah yang diketahui

1. Kelopak mata tampak menonjol saat berkedip. Ini bentuk di master rig, jadi terjadi di semua part.
2. Subtitle masih menyentuh mulut Damar sekitar 2 detik di detik 59–61, saat kamera paling dekat. Posisinya sudah di batas bawah zona aman.
3. Siluet di kaca Sh08 hitam pekat di Workbench. Periksa lagi di Eevee.
4. Suara Aris (L08, L09) dan Damar (L15) masih V5 dan belum diaudisi di V6.2.
5. Efek mundur 48 jam dan kartu BERSAMBUNG dibuat di `rakit.py` untuk preview. Versi HD V5 ada di `post_fx.py` milik Part 01.

## Langkah berikutnya, berurutan

1. Gung memilih suara. Isi `pilihan.json`, jalankan `audio`, `gambar`, `rakit semua`, `uji`.
2. Terapkan contoh suara yang dipilih ke semua baris tokoh yang sama di Part 01–03, supaya suaranya konsisten.
3. **Part 02** pakai `render_orchestrator_v6.py --episode SB01_P02`. Sebelum preview baru:
   - ubah kunci terakhir `KunciInggris` Sh06 dari Z 1.12 menjadi 1.09 (sudah ada di `Batch-V6.1/Episodes/SB01_P02.json`)
   - pakai `Props_P02_open.blend`, karena sendok menembus mangkuk di berkas lama
   - pakai `Assets/SB01_P02/Library-B/` bila Gung mengonfirmasi baju B untuk Part 02
   - tambah sampel frame terakhir tiap potongan di validator
   - usulan subtitle tambahan Codex menunggu izin Gung karena di luar `sub_id`
4. **Part 03** belum punya folder V6.2. Salin struktur `P01/`, ganti path Part dan rentang shot, dan periksa `tata.py` per shot. `visual.py`, `audio.py`, dan `rakit.py` masih memuat path Part-01 secara langsung.
5. HD setelah ACC: cek beberapa gambar Eevee dengan cahaya produksi dulu, baru render 1080×1920 24 fps. Jalur HD untuk V6.2 Part 01 belum dibuat.

## Aturan yang tetap berlaku

- Satu pekerjaan berat pada satu waktu. `v62.py` menolak jalan bila `lab.lock` dipakai atau render lain berjalan.
- Jangan melonggarkan guard: Blender dan perakitan 1.120 MiB, suara 6.144 MiB, swap 6 GB, disk 30 GiB, 300 detik.
- V5, `Aura-Video/`, dan `Serial-Section-B/` hanya dibaca. Jangan mengunggah apa pun.
- Bila gerbang QC gagal, perbaiki penyebabnya atau betulkan pengukurannya dengan bukti. Jangan menaikkan batas.
- Catatan antaragen ditulis di `KOORDINASI.md`.
