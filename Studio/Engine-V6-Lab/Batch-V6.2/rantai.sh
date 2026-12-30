#!/bin/bash
# Antrean semua episode: P02 mulai begitu P01 selesai, lalu P03, lalu E03. Satu render dalam satu waktu.
cd "$(dirname "$0")" || exit 1
until grep -q "TUNTAS. P01" P01/cek/produksi.log; do
  pgrep -f "produksi.py P01" >/dev/null || { echo "$(date +%H:%M) P01 berhenti sebelum tuntas, diulang"; python3 -B produksi.py P01 >> P01/cek/produksi.log 2>&1; }
  sleep 5
done
if [ ! -f P01/aris_baru.ok ]; then  # Om Aris rig baru di semua frame tempat dia terlihat
  echo "$(date +%H:%M) P01 ulang shot Aris"
  for ulang in 1 2 3; do python3 -B produksi.py P01 01 02 05 06 >> P01/cek/produksi.log 2>&1 && { touch P01/aris_baru.ok; break; }; sleep 20; done
  echo "$(date +%H:%M) P01 lengkap"
fi
for ep in P02 P03 E03; do
  until [ -f "$ep/siap.ok" ]; do sleep 5; done
  for ulang in 1 2 3; do
    echo "$(date +%H:%M) mulai $ep ($ulang)"; python3 -B produksi.py $ep >> $ep/cek/produksi.log 2>&1 && break
    echo "$(date +%H:%M) $ep berhenti, dicoba lagi"; sleep 30
  done
done
echo "$(date +%H:%M) antrean selesai"
