#!/bin/zsh
# mix -> gerbang Whisper -> cek true peak sesudah AAC
cd "$(dirname $0)"; P=../../../01R-Empat-Menit/Audio/.venv-voxcpm/bin/python
$P mix_ep2.py || exit 1; $P words_ep2.py 2>&1 | grep -v transformers
ffmpeg -v error -y -i Asep_Ep2_master.wav -c:a aac -b:a 256k _aac.m4a && ffmpeg -hide_banner -nostats -i _aac.m4a -af ebur128=peak=true -f null - 2>&1 | grep -E "I:|Peak:" | tail -2; rm -f _aac.m4a
