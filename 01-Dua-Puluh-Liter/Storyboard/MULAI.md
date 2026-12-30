# Dua Puluh Liter · Storyboard untuk Gemini

1. Buka [Studio-Gemini.html](Studio-Gemini.html) di browser. Pilih nomor panel dan tekan **Unduh** atau ambil langsung foto dari folder Panel. Tampilan [PDF 14 halaman](Storyboard-Dua-Puluh-Liter.pdf) memuat semua panel berurutan.
2. Untuk satu gambar, pilih **Foto** lalu **Salin prompt**. Unggah panel bersama [Loket.png](../Visual/Loket.png) untuk wajah dan latar, atau [Sebangku.png](../Visual/Sebangku.png) untuk bus. Tentukan rasio 9:16. Jika gambar di ponsel tidak bisa disalin dari tampilan pratinjau, buka HTML di browser atau salin dari Markdown.
3. Untuk produksi massal, gunakan [prompt utama](Gemini/Prompt-Gemini.md) dan satu paket di bawah. Ekstrak ZIP terlebih dahulu. Jika .md tidak diterima di antarmuka, tempel isi bagian yang dibutuhkan atau berikan sebagai teks biasa. Delegasi memerlukan dukungan dari alat yang dipakai. Status subagen harus sesuai pekerjaan yang benar-benar terjadi.
4. Sesudah menyetujui hasil foto, pilih **Video**, unggah foto final dan tempel prompt geraknya untuk satu klip. Klip diminta tanpa suara. Pertahankan naskah dubbing dan SRT asli sebagai acuan edit. Jangan mengunggah halaman PDF sebagai bingkai awal video.
5. Uji **P01, P07, P11, P35, P42** dahulu untuk mengecek ekspresi, pergantian tangan dan pencahayaan akhir. Jika ingin menghemat generasi, mulai dengan P01, P11 dan P12. Rangkaian ini menguji apakah perubahan sapaan membuat orang ingin tahu.

| Cerita | Panel | Paket prompt | Waktu |
|---|---|---|---|
| Harga | P01–P12 | [E01.md](Gemini/E01.md) | 51 detik |
| Struk | P13–P24 | [E02.md](Gemini/E02.md) | 55 detik |
| Sebangku | P25–P42 | [E03.md](Gemini/E03.md) | 68 detik |

## Catatan sebelum render

- Setiap file JPG di Panel berukuran 369 × 656 px. Ini acuan perencanaan dari tujuh lembar gambar AI. Gunakan prompt foto untuk membuat ulang secara detail pada resolusi produksi. Satu nomor shot utama dapat dipecah menjadi beberapa panel. Nomor P berlaku untuk seluruh trilogi, waktu mulai lagi dari nol per episode.
- **P07, P25, P35** menunjukkan gerak dan warna lengan. Bentuk pelat serta letak sekrup pada ilustrasi bervariasi. Kunci bentuk pelat P07 untuk render. Jarum di P25 dapat ditampilkan terpisah. Saat mengganti tangan, pertahankan sudut kamera dan latar.
- **P13** menampilkan contoh kipas kertas. Hitungan persis mengikuti naskah. Buat lapisan sebelas struk lama dan satu baru secara terpisah saat perlu memperlihatkan angka. Di **P10** tambahkan insert struk keluar dari celah dan masuk saku Sari.
- **P21** menetapkan karcis biru satu lubang. Abaikan lubang tambahan pada P27 dan gunakan karcis P21 di bangku. P39 harus memperlihatkan dua karcis, masing-masing satu lubang.
- **P24** memakai potret lama. Untuk kecocokan wajah maksimal, gunakan wajah petugas dari P29. Pada P28–P32 bahu belum ditambal. Lastri dan Sari tidak perlu berubah umur.
- **P37** menggambarkan jeriken tanpa tali. Jaga latar tetap dataran garam kering. **P40** menunjukkan arah tatap. Saat membuat ulang, letakkan tas di kursi tepat di sebelah Lastri seperti gerak P41, bukan di baris di depannya.
- Kalimat yang melintasi potongan gambar dicetak pada panel tempat ucapan dimulai. Teks properti sengaja disisakan kosong untuk ditambahkan saat edit. Data suara lengkap ada dalam Dubbing.md dan ID.srt per episode. Tidak ada audio sintetis atau video final dalam paket ini.
