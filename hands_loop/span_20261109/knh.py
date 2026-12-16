"""knh.py TAG HAND T0 T1: knuckle-line height above the white key tops and pad span during a window (p10/p50/p90 mm)."""
import json, os, sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout.rig.skeleton import Skeleton
tag, h, a, b = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
t = json.load(open("/home/frosty40/h3/pianoman/bench/%s/rach/take.json" % tag)); sk = Skeleton(h, thumb_axis=t.get("thumb_axis", "rest"))
rows = []
for fr in t["frames"][int(a * 60):int(b * 60)]:
    H = fr["hands"][h]; Wd, Hd, _ = sk.fk(np.array(H["root"]["rot"]), np.array(H["root"]["pos"]), H["angles"])
    kn = [Hd["finger%d-1" % f][2] for f in (2, 3, 4, 5)]; P = np.array(H["pads"])
    rows.append([1e3 * np.mean(kn), 1e3 * Hd["finger2-1"][2], 1e3 * Hd["finger5-1"][2], 1e3 * Hd["finger1-1"][2], 1e3 * abs(P[0][0] - P[4][0]), 1e3 * P[0][2], 1e3 * P[4][2]])
A = np.array(rows); print(tag, h, "knuckle z mean / index / pinky / thumb base z / thumb-pinky pad span / thumb pad z / pinky pad z, p50:", np.percentile(A, 50, 0).round(0), "span p90 %.0f" % np.percentile(A[:, 4], 90))
