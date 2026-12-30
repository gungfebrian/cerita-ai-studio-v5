#!/bin/zsh
# suara Mimpi Demam + kalimat Bagas Episode 2, satu per satu
cd "$(dirname "$0")/../.."
python3 -B v62.py P02 suara take 7,19,31 || exit 1
for s in 11 22 33; do python3 -B v62.py E03 suara --seeds $s || exit 1; done
echo "[TUNTAS] suara"
