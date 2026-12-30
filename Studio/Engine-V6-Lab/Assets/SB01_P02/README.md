# SB01 Part 02 • Model untuk Claude

Paket model Blender 5.3.1 untuk integrasi V6. Codex menyiapkan aset di `Studio/Engine-V6-Lab/Assets/SB01_P02/`. Claude mengerjakan adapter episode, blocking, animasi, audio, kamera dan preview. Baca manifest.json sebelum memuat library. Jangan mengganti sumber V5, master studio atau antrean aktif. Bila sudah ada rig yang berjalan, uji penggantian pada satu shot terisolasi.

## Model dan shot

| Shot | Pemeran | Properti dan catatan |
|---|---|---|
| Sh01 | DamarH, BagasH lalu Damar, Bagas | H menandai kostum pemakaman. Gunakan pose yang sama untuk tepukan bahu. Pertahankan hujan, air mata dan set asal. Tambahkan Bubur, Sendok dan HPBagas di ruang makan. |
| Sh02–03 | Damar, Bagas | Letakkan HPBagas di belakang telapak kiri. Jaga layar terbaca. Sendok terpisah dari Bubur agar bisa diaduk. |
| Sh04 | Damar, Notaris | MapBiru dan MapMerah memiliki ketebalan berbeda. Ganti ke Pasal saat map dibuka. |
| Sh05 | Damar | Tangan menyentuh MapBiru lalu mendorong MapMerah. |
| Sh06 | Damar, Hendra | Gunakan KunciInggris di grip kanan. |
| Sh07 | Damar, Hendra | Pertahankan pencahayaan bengkel dan bisikan Hendra. |
| Sh08 | Damar, Hendra | Muat SET_PosKopi dan CHAR_Saksi dari Master_Saksi.blend. Gunakan ROOT_Saksi untuk menempatkan siluet statis tanpa wajah. Jangan ungkap wajah saksi. |

## Memuat rig

Setiap file karakter berisi satu koleksi CHAR_nama. Contoh berikut untuk proses Blender terisolasi. Gunakan path absolut ke LAB. Helper menerima path absolut tanpa perlu mengubah MASTER_DIR di produksi.

```python
from pathlib import Path
import sys, bpy
lab = Path("/Users/gung/Documents/Codex/2026-12-29/new-chat/Cerita-AI/Studio/Engine-V6-Lab")
sys.path.insert(0, str(lab.parent / "Alat"))
from build_master_rigs import link_master_character
assets = lab / "Assets/SB01_P02/Library-B"
col, arm = link_master_character(str(assets / "Master_Damar.blend"), "CHAR_Damar")
arm["mouthOpen"] = 0.0
arm["browDownL"] = 0.55
arm["gripR"] = 0.4
for key in ("mouthOpen", "browDownL", "gripR"):
    arm.keyframe_insert(data_path=f'["{key}"]', frame=1)
arm.update_tag()
bpy.context.view_layer.update()
```

- Rig_Medium, 23 tulang, skala meter, +Z atas dan −Y depan, keyframe 24 fps. Gerakkan ROOT_nama untuk blocking atau armature untuk offset. Jangan menerapkan perpindahan dua kali. Kosongkan pose contoh sebelum memuat klip jika klip tidak menulis semua tulang. Pisahkan transform kepala agar skala 0.94 tetap terjaga.
- Kontrol armature bertipe float. Rentang eyeLookX dan eyeLookY dari −1 sampai 1, lainnya 0 sampai 1. Gunakan browDownL, browDownR, browRaise, blinkL, blinkR, smirk, frown, gripL, gripR. Pakai smirk dan frown bergantian. Saat netral keduanya 0.
- mouthOpen memakai amplitudo. Isi narrow 1 untuk vokal sempit dan 0 untuk lebar. Saat v ≤ 0.025 garis tunggal tertutup. Gerakkan hanya pembicara. Pendengar, narasi dan monolog batin memakai mouthOpen 0. Jangan memanggil set_master_mouth V5, menempelkan FlatMouth baru atau menambahkan Grip kedua. Mulut dan jari sudah terpasang. Gunakan interpolasi linear atau konstan untuk gerbang diam. Cek bentuk mulut saat dialog secara visual.
- grip_socket.l/r pada telapak, tap_socket.l/r pada jari, thumb_socket.l/r pada ibu jari, pat_socket.l/r pada bahu. Cari objek dalam koleksi aktor yang dimuat karena Blender dapat menambah akhiran .001. Pertahankan target IK dari properti di ruang dunia. Uji selisih kontak dan penetrasi mesh setelah animasi. Soket hanya titik acuan.
- Muat hanya koleksi PROP_nama yang diperlukan dari Props_P02.blend dengan helper yang sama. Nilai armature untuk properti adalah None. Tempatkan ulang ROOT_nama karena posisi simpan memakai tata letak inspeksi. HPBagas memakai properti screen pada ROOT_HPBagas. Gunakan nilai 0,1,2,3,4 dan interpolasi CONSTANT sesuai perubahan chat pada skrip sumber. Delapan tekstur episode sudah tertanam. Workbench warna material saja dapat menyembunyikan teks, cek UV dengan tekstur atau still produksi sebelum ACC. Jangan buat gelembung chat baru atau menimpa gambar bukti.
- Sertakan SHA-256 library yang digunakan di cache shot. Pelajari manifest per shot. Library tidak mengubah otomatis engine_core.actor(), lip-sync, aksi atau kamera. Jangan gandakan geometri lama dan baru.

## Pilihan kostum dan pemeriksaan

Gung memilih kemeja B untuk hasil akhir Damar. Gunakan `actors_B` untuk semua aktor, termasuk DamarH dan BagasH pada kilas balik pemakaman. Koleksi dan nama berkas sama dengan r1, foldernya berbeda. `design_preference` merekam pilihan ini. Loader perlu menerapkannya secara eksplisit. Periksa path dan SHA-256 berkas yang masuk cache lalu cek frame dari kedua periode. Simpan preview awal yang memakai r1 sebagai pembanding.

- `Library-B/` memuat enam rig. Damar memakai kemeja berkerah terbuka dengan kaus dalam. Bagas memakai lis kuning dan logo pada versi harian. BagasH memiliki air mata. Perbedaan fitur wajah paling jelas pada Bagas, Hendra dan notaris.
- `Library/` tetap memuat aktor r1 dengan detail Bagas, properti, Saksi dan lima set. Untuk tiap lokasi ambil koleksi dan World yang tercantum pada `stages`. HDRI bergantung pada berkas studio lokal. Tekstur bukti tertanam. Gunakan data `shots` untuk memilih aset per shot.
- Kedua kelompok rig diuji terpisah dengan link dan override serta append ke LibraryChar. Pemeriksaan ini mencakup kontrol wajah, tangan dan animasi uji. Tujuh properti diuji termasuk kelima keadaan layar. Lihat berkas JSON di QC. Kartu pemeran merupakan tampilan model dengan cahaya sederhana.
- Uji gerak, kontak, akting, bukti dan subtitle tetap memerlukan preview episode yang sudah dirakit. Frame ke-k preview 12 fps mengikuti frame 2k−1 pada timeline 24 fps. Tahap koordinasi saat ini berakhir di preview dan QC. Jangan mulai HD.
