#!/bin/bash
set -eu
cd "$(dirname "$0")"
base="$PWD"
lab="$(cd ../..;pwd)"
out=/Users/gung/Documents/Codex/2026-12-30/lia/outputs
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd "$lab"
guarded_preview(){
 python3 -B "$lab/Voice-V6.1/run.py" "$base/$1" "$2"
}
if [ "$1" = pilot ];then video=SB01-P01-Pilot-V61; zip=Pilot-V61-Edit; frames=179;else video=SB01-P01-V61-360p;zip=Part01-V61-Edit;frames=1049;fi
guarded_preview review.py "$1"
actual="$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames -of csv=p=0 "$base/$video.mp4")"
echo "$actual"; test "$actual" = "360,640,$frames"
ffprobe -v error -show_entries stream=codec_name,r_frame_rate,duration -of csv=p=0 "$base/$video.mp4"
cp "$base/$video.mp4" "$out/"
guarded_preview kit.py "$1"
unzip -tq "$base/$zip.zip"
cp "$base/$zip.zip" "$out/"
