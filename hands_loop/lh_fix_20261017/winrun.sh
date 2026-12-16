#!/bin/bash
# winrun.sh REPO OUTDIR "PIANO_OVR json" WIN...: solve suite test windows (suite time) in parallel with the code in REPO
REPO=$1; O=$(realpath -m $2); export PIANO_OVR=$3; shift 3
P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python; M=/home/frosty40/h3b_suite/examples/piano
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 HAND_SCALE=1
mkdir -p $O; cd $REPO; echo "$PIANO_OVR" > $O/ovr.json
declare -A W=([deb0]="39.9 12" [ks_deb]="50 12" [deb_end]="66 12" [ks_rach]="100 12" [rach2]="122 12" [rach3]="136 12" [ks_chop]="282 12" [chop2]="266 12")
for w in "$@"; do set -- ${W[$w]}
  ( /usr/bin/time -f "%e s" $P -m blockout.piano $M/knights_suite.mid $O/$w.json --feeling $M/knights_suite.feeling.json --start $1 --dur $2 --notes-out $O/$w.notes.json > $O/$w.log 2>&1 ) &
done; wait; echo done
