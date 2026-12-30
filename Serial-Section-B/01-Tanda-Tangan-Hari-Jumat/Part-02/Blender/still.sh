#!/bin/zsh
# still.sh Sh01:12,80 Sh05:900 [lebar] -> tmp/kf2/*.jpg (pratinjau, bukan keluaran akhir)
setopt nonomatch; cd "$(dirname $0)"; O=/Users/gung/.claude/jobs/06df149b/tmp/kf2; mkdir -p $O; W=${W:-432}
for a in $@; do s=${a%%:*}; rm -f $O/${s}_*; /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 3 --python shots/render_${s:l}.py -- --frames-dir $O --still ${a#*:} --w $W 2>&1 | grep -E "Error|error:|line [0-9]|SIAP|STILL|dilewati|HP"; done
