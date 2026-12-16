#!/bin/bash
G=/home/frosty40/h3/hands_loop/grace_20261016; S=/tmp/claude-1000/-home-frosty40-h3/a2330d3d-afd1-4c8f-acfe-5ce6771dc310/scratchpad
until grep -q RENDERED $G/render_suite.log 2>/dev/null; do sleep 10; done
W=$G/suite_g1/ks.wav
$G/sbs.sh $G/sbs/rach_wide.mp4 wide 100 110 $W "v18" /home/frosty40/h3/hands_loop/rebase_20261016/takes/v18/ks_v18.json 39.9 "new rig" /home/frosty40/h3/hands_loop/grace_20261016/suite_g1/suite.json 39.9
$G/sbs.sh $G/sbs/rach_rhand.mp4 rhand 100 106 $W "v18" /home/frosty40/h3/hands_loop/rebase_20261016/takes/v18/ks_v18.json 39.9 "new rig" /home/frosty40/h3/hands_loop/grace_20261016/suite_g1/suite.json 39.9
$G/sbs.sh $G/sbs/chopin_rhand.mp4 rhand 266 276 $W "v18" /home/frosty40/h3/hands_loop/rebase_20261016/takes/v18/ks_v18.json 39.9 "new rig" /home/frosty40/h3/hands_loop/grace_20261016/suite_g1/suite.json 39.9
$G/sbs.sh $G/sbs/chopin_swing_wide.mp4 wide 284 294 $W "v18" /home/frosty40/h3/hands_loop/rebase_20261016/takes/v18/ks_v18.json 39.9 "new rig" /home/frosty40/h3/hands_loop/grace_20261016/suite_g1/suite.json 39.9
$G/sbs.sh $G/sbs/chopin_swing_lhand.mp4 lhand 284 294 $W "v18" /home/frosty40/h3/hands_loop/rebase_20261016/takes/v18/ks_v18.json 39.9 "new rig" /home/frosty40/h3/hands_loop/grace_20261016/suite_g1/suite.json 39.9
$G/sbs.sh $G/sbs/deb_wide.mp4 wide 48 56 $W "v18" /home/frosty40/h3/hands_loop/rebase_20261016/takes/v18/ks_v18.json 39.9 "new rig" /home/frosty40/h3/hands_loop/grace_20261016/suite_g1/suite.json 39.9
$G/sbs.sh $G/sbs/deb_rhand.mp4 rhand 48 56 $W "v18" /home/frosty40/h3/hands_loop/rebase_20261016/takes/v18/ks_v18.json 39.9 "new rig" /home/frosty40/h3/hands_loop/grace_20261016/suite_g1/suite.json 39.9
$G/sbs.sh $G/sbs/brahms_wide.mp4 wide 0.5 12 $G/brahms.wav "v18 (never tuned on Brahms)" $S/base/brahms.json 0 "new rig" $G/brahms_g1/suite.json 0
$G/sbs.sh $G/sbs/brahms_rhand.mp4 rhand 0.5 12 $G/brahms.wav "v18" $S/base/brahms.json 0 "new rig" $G/brahms_g1/suite.json 0
$G/sbs.sh $G/sbs/turca_wide.mp4 wide 0.5 12 $G/turca.wav "v18 (never tuned on Alla Turca)" $S/base/turca.json 0 "new rig" $G/turca_g1/suite.json 0
$G/sbs.sh $G/sbs/rach_open_wide.mp4 wide 0.5 12 $G/rach_open.wav "v18 (Rach opening)" $S/base/rach_open.json 0 "new rig" $S/runs/land11/rach_open.json 0
echo SBS_DONE
