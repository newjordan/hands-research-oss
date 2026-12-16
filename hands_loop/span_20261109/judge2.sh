#!/bin/bash
# judge2.sh TAKE.json NOTES.json OUTDIR INST LABEL [FLANK 0|1]: judge from start + 1 s with the judge-contact worktree
P=/home/frosty40/h3_band_TFCV/.venv_blockout/bin/python
ACTION_FLANK=${6:-1} ACTION_KEY_MASS=0.2 OPENBLAS_NUM_THREADS=1 nice -n 19 $P - <<PY
import json, sys, numpy as np, contextlib, io
sys.path.insert(0, "/home/frosty40/h3b_pm_judge")
from blockout import action
F = "$1"; a = json.load(open(F)); t0 = a["start"] + 1.0; t1 = a["start"] + a["frames"][-1]["t"]
action.SECTIONS = {"track": (t0, t1)}; action.TRANSCRIBED = ()
with contextlib.redirect_stdout(io.StringIO()):
    action.main([F, "$2", "$3", "--no-audio", "--pedal", "none" if "$4" == "synth" else "harmony", "--t0", str(t0), "--t1", str(t1)])
r = json.load(open("$3/report.json"))["sections"]["track"]
print("%-22s notes %4d  sounded %5.1f%%  missed %3d  wrong %4d  twice %3d  p90 %3.0f ms" % ("$5", r["written"], r["sounded %"], r["missed"], r["wrong notes"], r["double blows"], r["timing |ms| p90"]))
PY
