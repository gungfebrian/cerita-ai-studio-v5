#!/bin/zsh
# finalize_ep2.sh <folder frame jpg> <folder kerja sementara> : subtitle -> MP4 -> QC terukur pada MP4 FINAL
set -e; setopt pipefail; cd "$(dirname $0)/.."; F=$1; W=$2; OUT=Output/Asep_Ep2_JuruParkirSemesta_FINAL.mp4; QC=Output/QC
N=$(ls $F/f_*.jpg | wc -l | tr -d ' '); [ $N = 1304 ] || { echo "GAGAL: frame $N/1304"; exit 2; }
SPY=../../01R-Empat-Menit/Audio/.venv-voxcpm/bin/python
ffmpeg -v error -y -framerate 24 -i $F/f_%05d.jpg -vf "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v h264_videotoolbox -profile:v high -q:v 92 -allow_sw 0 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -an -map_metadata -1 $W/bersih.mp4
$SPY Blender/subs_v5_ep2.py $W
$SPY ../../Studio/Alat/mux_subtitles_ffmpeg.py --video $W/bersih.mp4 --audio Audio/Asep_Ep2_master.wav --timeline $W/tl_v5.json --words $W/words_v5.json --out $OUT
echo "== PROBE"; ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames,pix_fmt,sample_rate:format=duration,size,bit_rate -of default=nw=1 $OUT
echo "== LOUDNESS pada MP4"; ffmpeg -hide_banner -nostats -i $OUT -af ebur128=peak=true -f null - 2>&1 | grep -A20 Summary | grep -E "I:|LRA:|Peak:"
echo "== HITAM/BEKU"; ffmpeg -hide_banner -nostats -i $OUT -vf "blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.0005:d=0.6" -an -f null - 2>&1 | grep -E "black_start|freeze_(start|dur)" || echo "tidak ada"
echo "== SILENCE"; ffmpeg -hide_banner -nostats -i $OUT -af silencedetect=n=-45dB:d=0.3 -vn -f null - 2>&1 | grep -oE "silence_(start|end|duration): [0-9.]+" | paste - - - || true
echo "== LOOP (SSIM frame akhir vs awal; pembanding: frame 0 vs 1)"
for p in "1303 0" "0 1"; do s=(${=p}); ffmpeg -hide_banner -nostats -i $F/f_$(printf %05d $s[1]).jpg -i $F/f_$(printf %05d $s[2]).jpg -lavfi ssim -f null - 2>&1 | grep -oE "All:[0-9.]+" | sed "s/^/$p /"; done
FR=(8 60 112 200 320 425 460 565 650 720 1000 1200); E=$(for f in $FR; do printf "+eq(n\,$f)"; done)
ffmpeg -v error -y -i $OUT -vf "select='${E:1}',scale=480:-1,tile=4x3" -fps_mode passthrough -frames:v 1 $QC/QC-12-Panel-Ep2.png; echo "$QC/QC-12-Panel-Ep2.png"
