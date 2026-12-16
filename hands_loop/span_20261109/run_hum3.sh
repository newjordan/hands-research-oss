#!/bin/bash
# run_hum3.sh: whole Rach, human hand, hum2s2 settings + REACH_NEAR (the near part of the other hand's chord takes a note a
# hand can't reach: Rach 121.2 / 129.0 s). 10 jobs.
L='{"mcp":{"abd":[-30,30]},"mcp_edge":{"abd":[-35,35]}}'; export HAND_ASSET=human HAND_SCALE=1 TRACKS_ONLY=rach
PIANO_OVR_EXTRA='{"WRIST_LAMBDA": 75.0, "EASE_LAMBDA": 18.75, "FINGER_LAMBDA": 37.5, "REACH_NEAR": true}' nice -n 19 ./bench_span.sh hum3s2 "$L" 10 > run/hum3s2.out 2>&1
echo DONE
