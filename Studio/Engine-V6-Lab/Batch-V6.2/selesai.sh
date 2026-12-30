#!/bin/bash
# selesai.sh EP "Nama": rakit final HD, cek otomatis, salin ke FINAL-HD, arsip vault lokal (tanpa push), kabari Codex. Jujur kalau ada yang gagal.
cd "$(dirname "$0")" || exit 1
EP=$1; NAMA=$2; mkdir -p FINAL-HD; rm -f "$EP/cek/hasil_hd.json"
python3 -B v62.py "$EP" rakithd > "$EP/cek/rakit_hd.out" 2>&1; kode=$?
python3 -B v62.py "$EP" uji > "$EP/cek/uji_hd.out" 2>&1; uji=$?
hasil=$(python3 - "$EP" <<'P'
import json,sys
try:
    h=json.load(open(sys.argv[1]+"/cek/hasil_hd.json")); print(f"{h['frame']} frame, {h['lufs']} LUFS, puncak {h['puncak_dbtp']} dBTP, sinkron mulut {h['sinkron_mulut']}, gagal: {', '.join(h['gagal']) or 'tidak ada'}")
except Exception as e: print("hasil cek tidak ada:", e)
P
)
f=$(ls "$EP"/keluar/*_V62_FINAL_HD.mp4 2>/dev/null | head -1)
if [ $kode = 0 ] && [ $uji = 0 ] && [ -n "$f" ]; then
  cp -c "$f" FINAL-HD/ 2>/dev/null || cp "$f" FINAL-HD/
  (cd ../../.. && python3 Studio/Alat/studio_vault.py snapshot -m "V6.2 final HD $EP") > "$EP/cek/vault.out" 2>&1 && v="arsip vault lokal ok" || v="arsip vault GAGAL"
  ./kabar.sh "$NAMA sudah dirakit, 1080x1920, Engine V6.2, narator lama. Cek otomatis lulus: $hasil. Uji kode lulus, $v. Berkas: Batch-V6.2/FINAL-HD/$(basename "$f"). Tinjauan gambar oleh Claude menyusul."
  echo "$(date +%H:%M) $EP jadi: $hasil"
else
  ./kabar.sh "$NAMA: frame lengkap, tetapi rakitan belum lulus (rakit $kode, uji $uji). $hasil. Claude memperbaiki, antrean berikutnya tetap jalan."
  echo "$(date +%H:%M) $EP BELUM LULUS rakit $kode uji $uji: $hasil"
fi
