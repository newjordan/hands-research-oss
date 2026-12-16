#!/bin/bash
# run_hum2.sh: whole Rach on the human hand after the thumb fix (06f6a5c defaults, wide spread): hum2 as is, hum2s2 with the
# wrist / ease / finger smoothing x (60/24)^2 (between hum1's x1 and hum1s4's x39). 6 jobs each.
L='{"mcp":{"abd":[-30,30]},"mcp_edge":{"abd":[-35,35]}}'; export HAND_ASSET=human HAND_SCALE=1 TRACKS_ONLY=rach
nice -n 19 ./bench_span.sh hum2 "$L" 6 > run/hum2.out 2>&1 &
PIANO_OVR_EXTRA='{"WRIST_LAMBDA": 75.0, "EASE_LAMBDA": 18.75, "FINGER_LAMBDA": 37.5}' nice -n 19 ./bench_span.sh hum2s2 "$L" 6 > run/hum2s2.out 2>&1 &
wait; echo DONE
