#!/bin/zsh
# still.sh <frames,csv> [lebar] -> tmp/kf + lembar kontak
cd "$(dirname $0)/.."; O=${OUT:-/Users/gung/.claude/jobs/06df149b/tmp/kf}; rm -rf $O; mkdir -p $O
/Applications/Blender.app/Contents/MacOS/Blender -b --python-exit-code 3 --python Blender/render_ep2.py -- --mode still --w ${2:-540} --out $O --frames $1 2>&1 | grep -E "Error|error|line [0-9]|BUILD|BAKE|EYES|DEDI|\[F\]" | tail -40
N=$(ls $O/f_*.png | wc -l); C=${COLS:-4}; ffmpeg -v error -y -pattern_type glob -i "$O/f_*.png" -vf "scale=480:-1,tile=${C}x$(( (N+C-1)/C ))" -frames:v 1 $O/sheet.png
