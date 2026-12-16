#!/bin/bash
# run_hum.sh: Rach on the human hand asset (HAND_ASSET=human, scale 1, wide spread): hum1 as is, hum1s4 with the wrist /
# ease / finger path smoothing rescaled from 24 to 60 fps (x (60/24)^4). 6 jobs each.
L='{"mcp":{"abd":[-30,30]},"mcp_edge":{"abd":[-35,35]}}'; export HAND_ASSET=human HAND_SCALE=1 TRACKS_ONLY=rach
nice -n 19 ./bench_span.sh hum1 "$L" 6 > run/hum1.out 2>&1 &
PIANO_OVR_EXTRA='{"WRIST_LAMBDA": 468.75, "EASE_LAMBDA": 117.1875, "FINGER_LAMBDA": 234.375}' nice -n 19 ./bench_span.sh hum1s4 "$L" 6 > run/hum1s4.out 2>&1 &
wait; echo DONE
