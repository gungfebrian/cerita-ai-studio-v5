# SB01 Part 02 · QC independen preview r1

**Tahan HD.** Prioritas revisi adalah posisi kepala di Sh01, pose kunci Inggris di Sh06 dan subtitle saat suara dimatikan. Uji ulang preview dengan kemeja B sebelum meminta persetujuan Gung.

Video yang diperiksa adalah SB01_P02_light_subtitle.mp4, 360 × 640, 12 fps, 84,67 detik. SHA-256 `722ababd1b7124a2868e4ed161f57c1d4a18a13affb2195e74ec27f23d7ebde3`. Kode k mengacu pada nomor frame preview mulai 1. Frame sumber global g = 2k−1 pada 24 fps. Kolom local24 di CSV dimulai lagi pada 1 tiap shot.

## Temuan yang perlu ditindaklanjuti

| Waktu dan frame | Bukti | Tindakan |
|---|---|---|
| 0–5,67 dtk · Sh01 f1–136, k1–68 | Permukaan kepala Damar dan Bagas berpotongan selama dua adegan tepukan. Kacamata mengenai kepala Bagas f1–100. Tangan kiri kedua tokoh beririsan f84–94. Jari kanan Bagas juga masuk ke kepalanya sendiri. | Pertahankan tepukan dan kesinambungan potongan, mundurkan kepala Bagas, arahkan siku keluar dan renggangkan tangan kiri. Cek dari samping serta dari kamera final. |
| 7,79–32,21 dtk · Sh02–03 | Ujung sendok mengenai sisi atas kerucut tertutup pada mangkuk di 586/586 frame. Tidak ada irisan dengan lis merah. Ini cacat geometri yang sulit dilihat dari kamera. | Kandidat Props_P02_open.blend sudah diuji dengan gerakan yang sama. Tidak ada perpotongan dengan keramik atau lis, kontak bubur bertahan 586/586. Uji visual sebelum mengadopsi. |
| 27–32 dtk · Sh03 | Percakapan dengan Ayah terbaca, balon jawaban lengkap hanya muncul menjelang pindah lokasi. Subtitle atas mengulang isi chat. | Tahan mimik dan layar saat pesan terkirim. Cek keterbacaan versi ponsel tanpa subtitle selama balon jawaban muncul. |
| 39,8–46,3 dtk · Sh04 | Tulisan utama terlihat. Akta menyebut “pengurus penuh”, narasi menyebut “pemilik penuh”. Ini perbedaan istilah dalam cerita. | Selaraskan naskah, bukti dan teks sebelum final. Akurasi hukum tidak dinilai dalam QC ini. |
| 55,3–60,2 dtk · Sh06 f4–19, 25–42, 48–65, 75–121 | Tangan kanan Hendra berpotongan dengan kepala selama 110 frame. Lengan dan kunci menghilang di balik pipi di sudut samping. | Majukan target tangan dan siku. Periksa siluet kunci di k665–723. Hindari mendekatkan kamera sebelum tangan terlihat. |
| 77,5–84,67 dtk · Sh08 | Wajah Saksi tidak terlihat, termasuk saat kamera mendekat. “BERSAMBUNG” mendahului narasi Jumat subuh. | Pertahankan misteri. Beri ruang untuk kalimat narator sebelum teks penutup. |

## Suara dan teks

Audio didengar sepanjang video. Pemeriksaan gambar dilakukan terpisah dengan suara dimatikan, melalui sampel berurutan, potongan detail dan analisis seluruh frame. Jalur dialog Bagas, Damar dan Hendra cocok dengan giliran. Semua 2.602 sampel aktor saat narasi atau diam memiliki satu garis mulut tertutup. Dari 768 sampel mulut terbuka, Damar mulai 12 ms lebih awal di g469, dalam satu frame. Tidak ditemukan pembicara yang tertukar. Musik dan suara ditinjau dari MP4 preview. Level mastering tidak diukur ulang.

Perbandingan luminans versi bersih dan bersubtitle mendeteksi 41 cue. Ruang kosong berikut menghilangkan sebagian arti jika penonton tidak menyalakan suara.

| Frame preview tanpa teks | Isi yang perlu dipertahankan |
|---|---|
| k1–44 | Penyitaan rumah sang tante |
| k97–135 | Bagas membahas utang solar dan bank |
| k450–459 | Pamannya lupa satu jebakan |
| k559–578 | Siapkan dua akta, Pak |
| k835–858 | CCTV depan memang gelap |

Usulan P02-ID-usulan.srt memuat 48 cue singkat, paling banyak dua baris. Gunakan pada video bersih dengan penempatan dinamis. Jangan ditumpuk ke video bersubtitle. SRT ini belum diuji dalam komposit. Cek kembali empat area rawan di sekitar layar HP, akta dan wajah Hendra. Teks pertanyaan penutup bisa dipisahkan dari subtitle ucapan.

## Cakupan teknis

- Kedua MP4 berhasil didekode, masing-masing 1.016 frame. Hash delapan klip dan signature aset cocok dengan data shot. Loader dan planner menggunakan Library/. Reproduksi pose 2.031 frame cocok dengan seluruh quaternion tulang dalam motion.json.
- Pemeriksaan BVH memakai mesh setelah deformasi untuk kepala, badan, tangan, lengan dan kaki utama antartokoh. Tidak terdeteksi irisan antartokoh lain setelah Sh01. Tidak mencakup semua aksesori, perabot, bahan, pencahayaan, atau efek HD.
- Pada r1 selalu ada setidaknya satu irisan lengan dengan badan per frame, bahkan setelah pengecualian pangkal bahu berdasarkan |x| pose awal ≥ 0,47 m. Tangan dan badan beririsan di 1.679 frame. Angka ini menghitung sentuhan permukaan termasuk lipatan kostum dan area di luar kamera. Ini bukan pengukuran kedalaman atau jumlah frame rusak. Prioritaskan yang merusak siluet.
- Uji terpisah tanpa render memuat enam rig dari Library-B/, memeriksa SHA dan atribut wardrobe B, lalu mengulangi pose dengan mangkuk baru. Irisan kepala Sh01 dan lengan-badan masih terdeteksi. Rig B belum terlihat di preview r1. Kaki terhadap perabot belum diukur.
- Kaos, Denim dan Selimut di Master_Saksi sudah disamakan dengan Base Color setelah preview dibuat. Geometri dan transformasi delapan objek tetap sama. Kandidat mangkuk dan usulan subtitle terpisah dari video yang ditinjau.
- qc-frames.csv mencatat semua frame sumber, termasuk frame genap yang tidak ditampilkan preview. Nomor cue di CSV berbasis 1. Nama mesh yang terdaftar menunjukkan irisan segitiga, termasuk kontak yang disengaja seperti menyentuh bahu dan mengaduk bubur.
