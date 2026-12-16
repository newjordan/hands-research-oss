"""thumbreach.py TAKE: per sampled thumb press: CMC-to-pad distance (mm), split across keys (+ = away from the fingers) /
along keys (+ = toward the fallboard) / down, with the end-bone heading; shows whether a straight thumb is forced by reach."""
import json, os, sys
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.rig.skeleton import Skeleton
d = json.load(open(sys.argv[1]))
for h in "RL":
    sk = Skeleton(h, thumb_axis=d.get("thumb_axis", "rest")); sg = 1 if h == "R" else -1; rows = []
    for fr in d["frames"][::6]:
        if not any(hf[0] == h and int(hf[1]) == 1 for hf in fr["press"].values()): continue
        H = fr["hands"][h]; Wd, Hd, _ = sk.fk(np.array(H["root"]["rot"]), np.array(H["root"]["pos"]), H["angles"])
        v = (np.array(H["pads"][0]) - Hd["finger1-1"]) * 1e3; y = Wd["finger1-3"][:, 1]
        rows.append((np.linalg.norm(v), -sg * v[0], v[1], -v[2], np.degrees(np.arctan2(sg * y[0], y[1])), Hd["finger1-1"][2] * 1e3))
    a = np.array(rows); good = a[:, 4] > -25
    for nm, m in (("along-key", good), ("across", ~good)):
        if m.sum(): print(h, nm, int(m.sum()), "dist/out/fwd/down/cmc z p50", np.median(a[m][:, [0, 1, 2, 3, 5]], 0).round(0), "dist p10-p90", np.percentile(a[m, 0], [10, 90]).round(0))
