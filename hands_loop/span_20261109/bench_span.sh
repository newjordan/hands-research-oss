#!/bin/bash
# bench_span.sh TAG 'RIG_LIMITS json' [JOBS]: the whole bench (hardest wide-chord tracks first) with the rig's joint limits
# overridden in every stage (solve, cleanup, stroke); each track judged from 1 s like the c33 rows (dev/rb/c33_1s.txt).
TAG=$1; export RIG_LIMITS="$2"; J=${3:-8}
B=/home/frosty40/h3/pianoman/bench; RB=/home/frosty40/h3/pianoman/dev/rb; P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python
cd $B
for t in ${TRACKS_ONLY:-rach fe053_prelude3 turca suite fe012_bach872 fe058_prelude8 fe033_fantaisie neon_arp}; do
  ONLY=$t JOBS=$J bash bench.sh $TAG
  D=$B/$TAG/$t; [ -f $D/stroke.json ] || continue
  inst=piano; [ $t = neon_arp ] && inst=synth
  T1=$($P -c "import json;a=json.load(open('$D/stroke.json'));print(a['start']+a['frames'][-1]['t'])")
  bash /home/frosty40/h3/pianoman/dev/judge_only.sh $D/stroke.json $D/notes.json $RB/${TAG}_${t}_1s $inst ${TAG}_${t}_1s 1.0 $T1 >> $RB/${TAG}_1s.txt
done
