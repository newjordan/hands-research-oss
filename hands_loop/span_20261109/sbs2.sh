#!/bin/bash
# sbs2.sh : the render + mux half of sbs.sh (Blender needs PYTHONHOME=/usr for numpy)
set -e
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 PYTHONHOME=/usr
O=$PWD/run/sbs; cd /home/frosty40/h3b_pianoman
c=$(python3 -c "import json;print(json.load(open('$O/c33.anim.json'))['centre_x'])")
for tag in c33 span1; do for r in 2100:2520 2520:2940; do
  nice -n 19 blender -b --factory-startup -t 2 -P blockout/blender_piano.py -- $O/$tag.anim.json $O/f_$tag --res 640x352 --frames $r \
    --view custom --eye $c,0.62,0.60 --look $c,0.0,0.02 --mark sides --hide case --aa FXAA > $O/$tag.$r.log 2>&1 &
done; done; wait
F=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
ffmpeg -y -loglevel error -framerate 60 -start_number 2100 -i $O/f_c33/f_%05d.png -framerate 60 -start_number 2100 -i $O/f_span1/f_%05d.png -filter_complex \
  "[0:v]drawtext=fontfile=$F:text='before':fontsize=20:fontcolor=white:x=12:y=12[a];[1:v]drawtext=fontfile=$F:text='wider finger spread':fontsize=20:fontcolor=white:x=12:y=12[b];[a][b]hstack[v]" \
  -map "[v]" -an -c:v libx264 -crf 22 -pix_fmt yuv420p $O/span1_rach_sbs.mp4
for k in c33:model span1:model c33:song; do t=${k%:*}; w=${k#*:}
  ffmpeg -y -loglevel error -ss 2 -t 14 -i $O/$t/$w.wav -c:a aac -b:a 160k $O/span1_rach_${t}_$w.m4a; done
echo DONE
