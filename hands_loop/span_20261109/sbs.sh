#!/bin/bash
# sbs.sh : c33 | span1 Rach 35-49 s, CPU draft render (Workbench on llvmpipe), keys from the working piano, as-played audio
set -e
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python; B=/home/frosty40/h3/pianoman/bench; O=$PWD/run/sbs; mkdir -p $O
SFZ=/home/frosty40/h3_band_TFCV/models/piano_dl/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/SalamanderGrandPiano-V3+20200602.sfz
cd /home/frosty40/h3b_pianoman
for tag in c33 span1; do
  ( ACTION_KEY_MASS=0.2 OPENBLAS_NUM_THREADS=1 nice -n 19 $P - <<PY > $O/$tag.judge.log 2>&1
import sys; sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout import action
action.SECTIONS = {"track": (35.0, 49.0)}; action.TRANSCRIBED = ()
action.main(["$B/$tag/rach/take.json", "$B/$tag/rach/notes.json", "$O/$tag", "--sfz", "$SFZ", "--t0", "33", "--t1", "50", "--write-anim", "$O/$tag.anim.json"])
PY
  ) &
done; wait
c=$(python3 -c "import json;print(json.load(open('$O/c33.anim.json'))['centre_x'])")
for tag in c33 span1; do for r in 2100:2520 2520:2940; do
  nice -n 19 blender -b --factory-startup -t 2 -P blockout/blender_piano.py -- $O/$tag.anim.json $O/f_$tag --res 640x352 --frames $r \
    --view custom --eye $c,0.62,0.60 --look $c,0.0,0.02 --mark sides --hide case --aa FXAA > $O/$tag.$r.log 2>&1 &
done; done; wait
F=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
ffmpeg -y -loglevel error -framerate 60 -start_number 2100 -i $O/f_c33/f_%05d.png -framerate 60 -start_number 2100 -i $O/f_span1/f_%05d.png \
  -ss 2 -t 14 -i $O/c33/model.wav -ss 2 -t 14 -i $O/span1/model.wav -filter_complex \
  "[0:v]drawtext=fontfile=$F:text='before (left ear)':fontsize=20:fontcolor=white:x=12:y=12[a];[1:v]drawtext=fontfile=$F:text='wider finger spread (right ear)':fontsize=20:fontcolor=white:x=12:y=12[b];[a][b]hstack[v];[2:a][3:a]amerge=inputs=2,pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c2+0.5*c3[au]" \
  -map "[v]" -map "[au]" -c:v libx264 -crf 22 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest $O/span1_rach_sbs.mp4
echo DONE
