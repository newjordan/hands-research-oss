#!/bin/bash
# sbs_hum3.sh : span1 (stock hand, frames reused from sbs.sh) | hum2 (human hand, thumb fixed) | hum2s2 (same, smoothing
# lambdas x 6.25), whole-piece takes, Rach 35-49 s. CPU draft render (Workbench on llvmpipe), as-played audio.
set -e
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
export HAND_ASSET=human HAND_SCALE=1 RIG_LIMITS='{"mcp":{"abd":[-30,30]},"mcp_edge":{"abd":[-35,35]}}'
P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python; B=/home/frosty40/h3/pianoman/bench; S=$PWD/run/sbs; O=$PWD/run/sbs_hum3; mkdir -p $O
SFZ=/home/frosty40/h3_band_TFCV/models/piano_dl/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/SalamanderGrandPiano-V3+20200602.sfz
cd /home/frosty40/h3b_pianoman
for tag in hum2 hum2s2; do
  ( ACTION_KEY_MASS=0.2 OPENBLAS_NUM_THREADS=1 nice -n 19 $P - <<PY > $O/$tag.judge.log 2>&1
import sys; sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout import action
action.SECTIONS = {"track": (35.0, 49.0)}; action.TRANSCRIBED = ()
action.main(["$B/$tag/rach/take.json", "$B/$tag/rach/notes.json", "$O/$tag", "--sfz", "$SFZ", "--t0", "33", "--t1", "50", "--write-anim", "$O/$tag.anim.json"])
PY
  ) &
done; wait
c=$(python3 -c "import json;print(json.load(open('$S/c33.anim.json'))['centre_x'])")
for tag in hum2 hum2s2; do for r in 2100:2520 2520:2940; do
  PYTHONHOME=/usr nice -n 19 blender -b --factory-startup -t 2 -P blockout/blender_piano.py -- $O/$tag.anim.json $O/f_$tag --res 640x352 --frames $r \
    --view custom --eye $c,0.62,0.60 --look $c,0.0,0.02 --mark sides --hide case --aa FXAA > $O/$tag.$r.log 2>&1 &
  sleep 45
done; done; wait
for tag in hum2 hum2s2; do echo "$tag frames $(ls $O/f_$tag | wc -l)"; done
F=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
ffmpeg -y -loglevel error -framerate 60 -start_number 2100 -i $S/f_span1/f_%05d.png -framerate 60 -start_number 2100 -i $O/f_hum2/f_%05d.png \
  -framerate 60 -start_number 2100 -i $O/f_hum2s2/f_%05d.png -filter_complex \
  "[0:v]drawtext=fontfile=$F:text='old hand':fontsize=20:fontcolor=white:x=12:y=12[a];[1:v]drawtext=fontfile=$F:text='human hand, thumb fixed':fontsize=20:fontcolor=white:x=12:y=12[b];[2:v]drawtext=fontfile=$F:text='human hand, steadied':fontsize=20:fontcolor=white:x=12:y=12[c];[a][b][c]hstack=inputs=3[v]" \
  -map "[v]" -an -c:v libx264 -crf 22 -pix_fmt yuv420p $O/hum3_rach_sbs.mp4
for t in hum2 hum2s2; do ffmpeg -y -loglevel error -ss 2 -t 14 -i $O/$t/model.wav -c:a aac -b:a 160k $O/hum3_rach_${t}_model.m4a; done
echo DONE
