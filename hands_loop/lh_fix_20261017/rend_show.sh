#!/bin/bash
# rend_show.sh ANIM.json OUTDIR CAM a:b : the show look (orange hands, white/black keys, navy case), 10 chunks in parallel
A=$1; O=$2; CAM=$3; R=$4; a=${R%:*}; b=${R#*:}; mkdir -p $O; cd /home/frosty40/h3b_v18t
case $CAM in
  lhand) ARGS="--view handcam --hand L --angle front3q --dist 0.42";;
  rhand) ARGS="--view handcam --hand R --angle front3q --dist 0.42";;
  lside) ARGS="--view handcam --hand L --angle side --dist 0.40";;
  wide) W=$O/_wide.json; python3 -c "
import json,sys; d=json.load(open('$A')); e=[float(v) for v in '${EYE:--0.02,-0.42,0.50}'.split(',')]; l=[float(v) for v in '${LOOK:--0.02,0.05,0.0}'.split(',')]
for f in d['frames']: f['cam']=dict(pos=e,look=l,up=[0,0,1],lens=30.0,hide_head=True,hide_body=True,hide_case=False)
json.dump(d,open('$W','w'))"; A=$W; ARGS="--view edit";;
esac
n=$(( (b-a+9)/10 ))
for k in $(seq 0 9); do s=$((a+k*n)); e=$((s+n)); [ $e -gt $b ] && e=$b; [ $s -ge $b ] && break
  HAND_SCALE=1 blender -b --factory-startup -P blockout/blender_piano.py -- $A $O $ARGS --look show --hide body --res 960x540 --frames $s:$e > /dev/null 2>&1 &
done; wait
