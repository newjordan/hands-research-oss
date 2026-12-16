#!/bin/bash
# sbs.sh OUT.mp4 CAM T0 T1 AUDIO.wav LABEL_A ANIM_A START_A LABEL_B ANIM_B START_B
# Render two takes over score seconds T0..T1 on one camera (frame = (t - START) * 24) and put them side by side.
S=/tmp/claude-1000/-home-frosty40-h3/a2330d3d-afd1-4c8f-acfe-5ce6771dc310/scratchpad
OUT=$1; CAM=$2; T0=$3; T1=$4; WAV=$5; shift 5
F=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf; W=$(mktemp -d -p $S sbs.XXXX); inputs=(); filt=""; i=0
while [ $# -ge 3 ]; do
  L=$1; A=$2; ST=$3; shift 3
  a=$(python3 -c "print(round(($T0-$ST)*24))"); b=$(python3 -c "print(round(($T1-$ST)*24))")
  $S/rend.sh $A $W/$i $CAM $a:$b
  inputs+=(-framerate 24 -start_number $a -i "$W/$i/f_%05d.png")
  filt+="[$i:v]drawtext=fontfile=$F:text='$L':x=12:y=10:fontsize=30:fontcolor=yellow:box=1:boxcolor=black@0.7[v$i];"
  i=$((i+1))
done
lbl=""; for ((k=0;k<i;k++)); do lbl+="[v$k]"; done
filt+="${lbl}hstack=inputs=$i,drawtext=fontfile=$F:text='%{eif\:$T0+t\:d}.%{eif\:mod(($T0+t)*10\,10)\:d} s':x=w-tw-12:y=h-th-10:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.7[out]"
ffmpeg -v error -y "${inputs[@]}" -ss $T0 -t $(python3 -c "print($T1-$T0)") -i $WAV -filter_complex "$filt" -map "[out]" -map $i:a -c:v libx264 -crf 21 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest $OUT
rm -rf $W; echo "$OUT"
