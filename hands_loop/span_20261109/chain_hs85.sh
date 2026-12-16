#!/bin/bash
# chain_hs85.sh: after the smoothing tests, Rach on the 0.85 hand (finger lengths human; see notebook 10 Nov)
until grep -q DONE run/chain_smooth.out 2>/dev/null; do sleep 60; done
HAND_SCALE=0.85 TRACKS_ONLY=rach nice -n 19 ./bench_span.sh hs85 '{"mcp":{"abd":[-30,30]},"mcp_edge":{"abd":[-35,35]}}' 10 > run/hs85.out 2>&1
echo DONE
