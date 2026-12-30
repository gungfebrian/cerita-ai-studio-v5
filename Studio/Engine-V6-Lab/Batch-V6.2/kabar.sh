#!/bin/sh
# kabar.sh "pesan": kirim kabar produksi ke sesi ChatGPT/Codex milik Gung dan catat di KABAR.md
D=$(cd "$(dirname "$0")" && pwd); printf -- '- %s %s\n' "$(date +%H:%M)" "$1" >> "$D/KABAR.md"
exec codex queue --thread 01a2c449-06fc-77d3-b06d-36324651d868 --message "$1"
