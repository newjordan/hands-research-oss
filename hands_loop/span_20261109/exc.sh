#!/bin/bash
# exc.sh TAG [START DUR]: a short Rach excerpt (default 33 s + 17 s, the clip's window) through blockout.pianoman at 60 fps
# with the caller's env (HAND_ASSET, HAND_ASSET_DIR, RIG_LIMITS, PIANO_OVR_EXTRA ...), judged from 1 s in on the working
# piano. One row appended to run/exc.txt. For quick rig trials before a whole-piece bench.
TAG=$1; S=${2:-33}; DUR=${3:-17}
P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python; D=/home/frosty40/h3/pianoman/bench/exc/$TAG; mkdir -p $(dirname $D); H=$PWD
cd /home/frosty40/h3b_pianoman
PIANOMAN_PART_S=8 nice -n 19 $P -m blockout.pianoman examples/piano/rach_prelude_op3_no2.mid $D --instrument piano --fps 60 --jobs 3 --start $S --dur $DUR > $D.log 2>&1 || { echo "$TAG FAILED" >> $H/run/exc.txt; exit 1; }
T1=$($P -c "import json;a=json.load(open('$D/stroke.json'));print(a['start']+a['frames'][-1]['t'])")
bash /home/frosty40/h3/pianoman/dev/judge_only.sh $D/stroke.json $D/notes.json $D/judge piano $TAG 1.0 $T1 >> $H/run/exc.txt
