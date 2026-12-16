#!/bin/bash
# sbs_hum2.sh : span1 (stock hand) | hum1 (human hand before the thumb fix) | def1 (human hand, thumb fixed: the 17 s
# excerpt take exc/def1, start 33 s), Rach 35-49 s. Old panes' frames reused from sbs.sh / sbs_hum.sh. CPU draft render.
set -e
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export HAND_ASSET=human HAND_SCALE=1 RIG_LIMITS='{"mcp":{"abd":[-30,30]},"mcp_edge":{"abd":[-35,35]}}'
P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python; E=/home/frosty40/h3/pianoman/bench/exc/def1; S=$PWD/run/sbs; H=$PWD/run/sbs_hum; O=$PWD/run/sbs_hum2; mkdir -p $O
SFZ=/home/frosty40/h3_band_TFCV/models/piano_dl/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/SalamanderGrandPiano-V3+20200602.sfz
cd /home/frosty40/h3b_pianoman
ACTION_KEY_MASS=0.2 OPENBLAS_NUM_THREADS=1 nice -n 19 $P - <<PY > $O/def1.judge.log 2>&1
import sys; sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout import action
action.SECTIONS = {"track": (35.0, 49.0)}; action.TRANSCRIBED = ()
action.main(["$E/take.json", "$E/notes.json", "$O/def1", "--sfz", "$SFZ", "--t0", "33", "--t1", "50", "--write-anim", "$O/def1.anim.json"])
PY
$P -c "import json;a=json.load(open('$O/def1.anim.json'));print('anim frames', len(a['frames']), 'start', a.get('start'))"
c=$(python3 -c "import json;print(json.load(open('$S/c33.anim.json'))['centre_x'])")
for r in 120:330 330:540 540:750 750:960; do
  PYTHONHOME=/usr nice -n 19 blender -b --factory-startup -t 2 -P blockout/blender_piano.py -- $O/def1.anim.json $O/f_def1 --res 640x352 --frames $r \
    --view custom --eye $c,0.62,0.60 --look $c,0.0,0.02 --mark sides --hide case --aa FXAA > $O/def1.$r.log 2>&1 &
  sleep 45
done; wait
ls $O/f_def1 | wc -l
F=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
ffmpeg -y -loglevel error -framerate 60 -start_number 2100 -i $S/f_span1/f_%05d.png -framerate 60 -start_number 2100 -i $H/f_hum1/f_%05d.png \
  -framerate 60 -start_number 120 -i $O/f_def1/f_%05d.png -filter_complex \
  "[0:v]drawtext=fontfile=$F:text='old hand':fontsize=20:fontcolor=white:x=12:y=12[a];[1:v]drawtext=fontfile=$F:text='human hand, before':fontsize=20:fontcolor=white:x=12:y=12[b];[2:v]drawtext=fontfile=$F:text='human hand, thumb fixed':fontsize=20:fontcolor=white:x=12:y=12[c];[a][b][c]hstack=inputs=3[v]" \
  -map "[v]" -an -c:v libx264 -crf 22 -pix_fmt yuv420p $O/hum2_rach_sbs.mp4
ffmpeg -y -loglevel error -ss 2 -t 14 -i $O/def1/model.wav -c:a aac -b:a 160k $O/hum2_rach_def1_model.m4a
echo DONE
