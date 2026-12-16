#!/bin/bash
# sbs_loop1.sh : span1 (stock hand) | hum2s2 (human hand, the loop's baseline), whole-piece takes, Rach 108-120 s (the left
# hand's octave chords). CPU draft render (Workbench on llvmpipe), as-played audio per take.
set -e
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2
P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python; B=/home/frosty40/h3/pianoman/bench; O=$PWD/run/sbs_loop1; mkdir -p $O
SFZ=/home/frosty40/h3_band_TFCV/models/piano_dl/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/SalamanderGrandPiano-V3+20200602.sfz
HUM="HAND_ASSET=human HAND_SCALE=1"
cd /home/frosty40/h3b_pianoman
for tag in span1 hum2s2; do [ -f $O/$tag.anim.json ] && continue
  E=""; [ $tag = hum2s2 ] && E=$HUM
  ( env $E ACTION_KEY_MASS=0.2 OPENBLAS_NUM_THREADS=1 nice -n 19 $P - <<PY > $O/$tag.judge.log 2>&1
import sys; sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout import action
action.SECTIONS = {"track": (108.0, 120.0)}; action.TRANSCRIBED = ()
action.main(["$B/$tag/rach/take.json", "$B/$tag/rach/notes.json", "$O/$tag", "--sfz", "$SFZ", "--t0", "106", "--t1", "121", "--write-anim", "$O/$tag.anim.json"])
PY
  ) &
done; wait
c=0.03   # the hands in this window run x -0.38 .. 0.40 (take centre_x -0.135 cut the right hand off)
for tag in span1 hum2s2; do E=""; [ $tag = hum2s2 ] && E=$HUM; for r in 6480:6840 6840:7200; do
  env $E PYTHONHOME=/usr nice -n 19 blender -b --factory-startup -t 2 -P blockout/blender_piano.py -- $O/$tag.anim.json $O/f_$tag --res 640x352 --frames $r \
    --view custom --eye $c,0.62,0.60 --look $c,0.0,0.02 --mark sides --hide case --aa FXAA > $O/$tag.$r.log 2>&1 &
  sleep 45
done; done; wait
for tag in span1 hum2s2; do echo "$tag frames $(ls $O/f_$tag | wc -l)"; done
F=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
ffmpeg -y -loglevel error -framerate 60 -start_number 6480 -i $O/f_span1/f_%05d.png -framerate 60 -start_number 6480 -i $O/f_hum2s2/f_%05d.png -filter_complex \
  "[0:v]drawtext=fontfile=$F:text='old hand':fontsize=20:fontcolor=white:x=12:y=12[a];[1:v]drawtext=fontfile=$F:text='human hand (now)':fontsize=20:fontcolor=white:x=12:y=12[b];[a][b]hstack=inputs=2[v]" \
  -map "[v]" -an -c:v libx264 -crf 22 -pix_fmt yuv420p $O/loop1_rach_sbs.mp4
for t in span1 hum2s2; do ffmpeg -y -loglevel error -ss 2 -t 12 -i $O/$t/model.wav -c:a aac -b:a 160k $O/loop1_rach_${t}_model.m4a; done
echo DONE
