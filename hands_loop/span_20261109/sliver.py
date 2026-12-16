"""sliver.py TAKE NOTES OUT T0 T1: judge the take (0.2 kg keys, judge worktree) and split the blows by how far inside
its key's edge the launching skin point sat (mm): matched notes vs unmatched (wrong / double) blows."""
import json, os, sys, contextlib, io
os.environ["ACTION_KEY_MASS"] = "0.2"; os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, "/home/frosty40/h3b_pm_judge")
import numpy as np
from blockout import action
F, N, O, t0, t1 = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
action.SECTIONS = {"track": (t0, t1)}; action.TRANSCRIBED = ()
with contextlib.redirect_stdout(io.StringIO()):
    action.main([F, N, O, "--no-audio", "--pedal", "harmony", "--t0", str(t0), "--t1", str(t1)])
r = json.load(open(O + "/report.json"))["sections"]["track"]
print("sounded %.1f%% missed %d wrong %d twice %d" % (r["sounded %"], r["missed"], r["wrong notes"], r["double blows"]))
blows = json.load(open(O + "/played.json")); blows = blows["blows"] if isinstance(blows, dict) else blows
notes = json.load(open(N)); notes = notes["notes"] if isinstance(notes, dict) else notes
m = action.match(blows, notes, t0, t1); used = set(m.values())
good = np.array([b["edge_in"] for j, b in enumerate(blows) if j in used and b.get("edge_in") is not None]) * 1000
bad = np.array([b["edge_in"] for j, b in enumerate(blows) if j not in used and b.get("edge_in") is not None and t0 <= b["t_on"] < t1]) * 1000
for nm, a in (("matched", good), ("unmatched", bad)):
    print("%-9s n %4d  launching point inside its key edge: <0.5 mm %3.0f%%  <1 %3.0f%%  <2 %3.0f%%  <3 %3.0f%%  <5 %3.0f%%  p50 %.1f mm" % (
        nm, len(a), *(100 * (a < v).mean() for v in (0.5, 1, 2, 3, 5)), np.median(a)))
for key, unit, cuts in (("overlap", 1000, (1, 2, 3, 4, 6)), ("npts", 1, (2, 4, 8, 16, 32))):
    for nm, sel in (("matched", lambda j: j in used), ("unmatched", lambda j: j not in used)):
        a = np.array([b[key] for j, b in enumerate(blows) if sel(j) and b.get("edge_in") is not None and t0 <= b["t_on"] < t1]) * unit
        print("%-9s %-7s at launch: " % (nm, key) + "  ".join("<%g %3.0f%%" % (c, 100 * (a < c).mean()) for c in cuts) + "  p50 %.1f" % np.median(a))
# unmatched split: same pitch as a written note within 0.5 s (a double) or not (a wrong key)
on = {}
for n in notes: on.setdefault(n[2], []).append(n[0])
for nm, want in (("wrong key", False), ("double", True)):
    a = np.array([b["overlap"] for j, b in enumerate(blows) if j not in used and t0 <= b["t_on"] < t1 and b.get("edge_in") is not None
                  and (any(abs(b["t_on"] - s) < 0.5 for s in on.get(b["pitch"], [])) == want)]) * 1000
    if len(a): print("%-9s n %3d overlap mm: <1 %3.0f%%  <2 %3.0f%%  <3 %3.0f%%  <4 %3.0f%%  p50 %.1f" % (nm, len(a), *(100 * (a < c).mean() for c in (1, 2, 3, 4)), np.median(a)))
