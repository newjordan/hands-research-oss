#!/bin/bash
# chain_smooth.sh: when hs80's Rach row lands, stop the hs80 bench (other tracks wait) and solve Rach twice more on the
# same hand with the wrist / ease / finger path smoothing rescaled from 24 to 60 fps: x (60/24)^2 (hs80s2) and ^4 (hs80s4).
RB=/home/frosty40/h3/pianoman/dev/rb; L='{"mcp":{"abd":[-30,30]},"mcp_edge":{"abd":[-35,35]}}'
until grep -q rach $RB/hs80_1s.txt 2>/dev/null; do sleep 60; done
for p in $(pgrep -f "bench_span.sh hs80 "); do
  kids=$(pgrep -P $p); gk=""; for k in $kids; do gk="$gk $(pgrep -P $k)"; done; ggk=""; for k in $gk; do ggk="$ggk $(pgrep -P $k)"; done
  kill $p $kids $gk $ggk 2>/dev/null
done
sleep 5
one() { # TAG factor
  PIANO_OVR_EXTRA=$(python3 -c "print('{\"WRIST_LAMBDA\": %g, \"EASE_LAMBDA\": %g, \"FINGER_LAMBDA\": %g}' % (12*$2, 3*$2, 6*$2))") \
  HAND_SCALE=0.8 TRACKS_ONLY=rach nice -n 19 ./bench_span.sh $1 "$L" 6 > run/$1.out 2>&1
}
export -f one
one hs80s2 6.25 & one hs80s4 39.0625 & wait
echo DONE
