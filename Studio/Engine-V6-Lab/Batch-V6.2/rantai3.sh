#!/bin/bash
# Antrean sisa: P02, P03, E03 berurutan. Tiap episode langsung dirakit, dicek, diarsipkan, dan dikabarkan.
cd "$(dirname "$0")" || exit 1
nama() { case $1 in P02) echo "Episode 2";; P03) echo "Episode 3";; E03) echo "Episode spesial Mimpi Demam";; esac; }
for ep in ${@:-P02 P03 E03}; do
  for ulang in 1 2 3 4 5; do
    echo "$(date +%H:%M) mulai $ep ($ulang)"; python3 -B produksi.py $ep >> $ep/cek/produksi.log 2>&1 && { ./selesai.sh $ep "$(nama $ep)"; break; }
    echo "$(date +%H:%M) $ep berhenti, dicoba lagi"; sleep 30
  done
done
echo "$(date +%H:%M) antrean selesai"
